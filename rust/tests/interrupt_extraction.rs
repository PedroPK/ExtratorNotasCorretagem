//! Parada da leitura com leitura simulada e barreiras, sem PDFs reais.

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::model::{FileMetrics, Operation};
use extrator_notas_corretagem::pipeline::{process_path, FileReader, ReadControl};
use std::fs;
use std::path::Path;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Barrier};

const FILES: usize = 6;
const WORKERS: usize = 2;

fn workspace() -> (tempfile::TempDir, Config) {
    let root = tempfile::tempdir().unwrap();
    fs::create_dir_all(root.path().join("input")).unwrap();
    fs::create_dir_all(root.path().join("resouces")).unwrap();
    for index in 0..FILES {
        fs::write(root.path().join("input").join(format!("{index}.pdf")), b"x").unwrap();
    }
    let config = Config::load_from_root(root.path());
    (root, config)
}

fn record(name: &str) -> (Vec<Operation>, FileMetrics) {
    let operation = Operation {
        // Uma data por arquivo: a reconciliação mantém um só arquivo por data.
        data: format!("10/05/2026-{name}"),
        ticker: "PETR4".into(),
        operacao: "C".into(),
        quantidade: name.into(),
        preco: "1.00".into(),
        origem: name.into(),
        arquivo: name.into(),
        pagina: None,
    };
    let metrics = FileMetrics {
        file_name: name.into(),
        status: "success".into(),
        page_count: 1,
        records_extracted: 1,
        elapsed_seconds: 0.0,
        avg_seconds_per_page: 0.0,
        avg_seconds_per_record: 0.0,
        pages: vec![],
        error: None,
    };
    (vec![operation], metrics)
}

struct Probe {
    started: Arc<AtomicUsize>,
    stop: Arc<AtomicBool>,
    commits: Arc<AtomicUsize>,
    control: ReadControl,
}

/// A parada é pedida quando `together` leituras estão em andamento ao mesmo tempo.
fn probe(together: usize, ask_stop: bool) -> Probe {
    let started = Arc::new(AtomicUsize::new(0));
    let stop = Arc::new(AtomicBool::new(false));
    let commits = Arc::new(AtomicUsize::new(0));
    let barrier = Arc::new(Barrier::new(together));
    let reader: FileReader = {
        let (started, stop) = (Arc::clone(&started), Arc::clone(&stop));
        Arc::new(move |_config, task| {
            let order = started.fetch_add(1, Ordering::SeqCst);
            if order < together {
                if barrier.wait().is_leader() && ask_stop {
                    stop.store(true, Ordering::SeqCst);
                }
                // Ninguém termina antes de o sinal estar ligado.
                barrier.wait();
            }
            record(&task.name)
        })
    };
    let control = ReadControl {
        job_id: "job-teste".into(),
        stop_requested: {
            let stop = Arc::clone(&stop);
            Arc::new(move || stop.load(Ordering::SeqCst))
        },
        begin_commit: {
            let (stop, commits) = (Arc::clone(&stop), Arc::clone(&commits));
            Arc::new(move || {
                commits.fetch_add(1, Ordering::SeqCst);
                !stop.load(Ordering::SeqCst)
            })
        },
        reader: Some(reader),
    };
    Probe {
        started,
        stop,
        commits,
        control,
    }
}

fn run(config: &Config, root: &Path, parallel: bool, control: ReadControl) -> Vec<Operation> {
    // A quantidade de workers vem do ambiente padrão (2) da configuração.
    process_path(
        config,
        &root.join("input"),
        None,
        "name",
        parallel,
        None,
        Some(control),
    )
}

fn stats_files(config: &Config) -> usize {
    fs::read_dir(config.stats_folder())
        .map(|entries| entries.count())
        .unwrap_or(0)
}

#[test]
fn sequential_stop_starts_no_new_file_and_writes_no_statistics() {
    let (root, config) = workspace();
    let probe = probe(1, true);
    let operations = run(&config, root.path(), false, probe.control);
    assert!(probe.stop.load(Ordering::SeqCst));
    assert_eq!(probe.started.load(Ordering::SeqCst), 1);
    assert!(operations.is_empty());
    assert_eq!(stats_files(&config), 0);
}

#[test]
fn parallel_stop_finishes_only_the_files_already_being_read() {
    let (root, config) = workspace();
    let probe = probe(WORKERS, true);
    let operations = run(&config, root.path(), true, probe.control);
    assert_eq!(probe.started.load(Ordering::SeqCst), WORKERS);
    assert!(operations.is_empty());
    assert_eq!(stats_files(&config), 0);
    // Os parciais ficam na pasta do job, para quem pediu a parada apagar.
    let parts = config.jobs_folder().join("job-teste").join("parts");
    assert_eq!(fs::read_dir(parts).unwrap().count(), WORKERS);
}

#[test]
fn sequential_without_stop_passes_the_point_of_no_return_before_statistics() {
    let (root, config) = workspace();
    let probe = probe(1, false);
    let operations = run(&config, root.path(), false, probe.control);
    assert_eq!(operations.len(), FILES);
    assert_eq!(probe.commits.load(Ordering::SeqCst), 1);
    assert_eq!(stats_files(&config), 1);
}

#[test]
fn parallel_without_stop_reads_every_file() {
    let (root, config) = workspace();
    let probe = probe(WORKERS, false);
    let operations = run(&config, root.path(), true, probe.control);
    assert_eq!(probe.started.load(Ordering::SeqCst), FILES);
    assert_eq!(operations.len(), FILES);
    assert_eq!(stats_files(&config), 1);
}

#[test]
fn refused_point_of_no_return_discards_everything_on_the_error_path() {
    let (root, config) = workspace();
    let mut probe = probe(1, false);
    probe.control.begin_commit = Arc::new(|| false);
    let missing = root.path().join("nao-existe");
    for parallel in [false, true] {
        let operations = process_path(
            &config,
            &missing,
            None,
            "name",
            parallel,
            None,
            Some(probe.control.clone()),
        );
        assert!(operations.is_empty());
    }
    assert_eq!(stats_files(&config), 0);
}

#[test]
fn a_panic_while_reading_loses_only_that_file_in_both_modes() {
    for parallel in [false, true] {
        let (root, config) = workspace();
        let mut probe = probe(1, false);
        probe.control.reader = Some(Arc::new(|_, task| {
            if task.name == "2.pdf" {
                panic!("leitura quebrou");
            }
            record(&task.name)
        }));
        let operations = run(&config, root.path(), parallel, probe.control);
        assert_eq!(operations.len(), FILES - 1, "parallel={parallel}");

        let entry = fs::read_dir(config.stats_folder())
            .unwrap()
            .next()
            .unwrap()
            .unwrap();
        let stats: serde_json::Value =
            serde_json::from_str(&fs::read_to_string(entry.path()).unwrap()).unwrap();
        assert_eq!(stats["totals"]["processed_files"], FILES - 1);
        assert_eq!(stats["totals"]["failed_files"], 1);
    }
}

#[test]
fn a_panic_after_the_stop_still_discards_everything_in_both_modes() {
    for parallel in [false, true] {
        let (root, config) = workspace();
        let together = if parallel { WORKERS } else { 1 };
        let mut probe = probe(together, true);
        let read = probe.control.reader.take().unwrap();
        probe.control.reader = Some(Arc::new(move |config, task| {
            // A leitura da sonda liga a parada; depois dela, o arquivo quebra.
            read(config, task);
            panic!("leitura quebrou");
        }));
        let operations = run(&config, root.path(), parallel, probe.control);
        assert!(operations.is_empty(), "parallel={parallel}");
        assert_eq!(probe.started.load(Ordering::SeqCst), together);
        assert_eq!(stats_files(&config), 0);
    }
}

#[test]
fn a_panic_outside_the_reading_reaches_the_caller_in_both_modes() {
    let (root, config) = workspace();
    for parallel in [false, true] {
        let probe = probe(1, false);
        let outcome = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            process_path(
                &config,
                &root.path().join("input"),
                None,
                "name",
                parallel,
                Some(Arc::new(|_| panic!("progresso quebrou"))),
                Some(probe.control),
            )
        }));
        assert!(outcome.is_err(), "parallel={parallel}");
    }
    assert_eq!(stats_files(&config), 0);
}
