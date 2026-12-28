//! Processo leitor: parada no meio de um arquivo ou imagem, sem PDFs reais.
//!
//! A leitura presa é um processo de verdade: este mesmo executável de testes,
//! rodando só `hung_reader`. Ele se conecta ao teste e nunca responde; a conexão
//! só se fecha quando o processo morre.

#[allow(dead_code)]
mod common;
mod web_support;

use axum::http::StatusCode;
use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::jobs::{JobStatus, CANCELLED_MESSAGE};
use extrator_notas_corretagem::listing::{Task, TaskKind};
use extrator_notas_corretagem::pipeline::{process_path, read_task, ReadControl};
use extrator_notas_corretagem::readers::{serve, ReaderPool, DIED_MESSAGE, READER_FLAG};
use extrator_notas_corretagem::web::{router_with, WebDeps};
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};
use web_support::*;

const ADDRESS: &str = "EXTRATOR_TESTE_LEITOR";
const STOP_LIMIT: Duration = Duration::from_secs(3);
const WAIT: Duration = Duration::from_secs(60);

/// Roda só no processo filho; na suíte normal não faz nada.
#[test]
#[ignore]
fn hung_reader() {
    let Ok(address) = std::env::var(ADDRESS) else {
        return;
    };
    let mut connection = TcpStream::connect(address).unwrap();
    connection.write_all(b"lendo").unwrap();
    loop {
        std::thread::park();
    }
}

struct Probe {
    listener: TcpListener,
    readings: Vec<TcpStream>,
}

impl Probe {
    fn new() -> Self {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        Self {
            listener,
            readings: Vec::new(),
        }
    }

    fn pool(&self) -> Arc<ReaderPool> {
        let args = ["hung_reader", "--exact", "--ignored", "--nocapture"];
        let address = self.listener.local_addr().unwrap().to_string();
        Arc::new(ReaderPool::new(
            std::env::current_exe().unwrap(),
            args.iter().map(Into::into).collect(),
            vec![(ADDRESS.into(), address.into())],
        ))
    }

    async fn wait_reading(&mut self) {
        let deadline = Instant::now() + WAIT;
        let mut stream = loop {
            match self.listener.accept() {
                Ok((stream, _)) => break stream,
                Err(_) => assert!(Instant::now() < deadline, "a leitura não começou"),
            }
            tokio::time::sleep(Duration::from_millis(10)).await;
        };
        stream.set_nonblocking(false).unwrap();
        stream.set_read_timeout(Some(WAIT)).unwrap();
        let mut hello = [0; 5];
        stream.read_exact(&mut hello).unwrap();
        self.readings.push(stream);
    }

    /// O fim da conexão (ou o reset, no Windows) só vem com o processo morto.
    fn assert_gone(&mut self) {
        for stream in &mut self.readings {
            stream.set_read_timeout(Some(STOP_LIMIT)).unwrap();
            match stream.read(&mut [0; 8]) {
                Ok(read) => assert_eq!(read, 0),
                Err(error) => assert_eq!(error.kind(), std::io::ErrorKind::ConnectionReset),
            }
        }
    }
}

fn entries(folder: &Path) -> usize {
    std::fs::read_dir(folder)
        .map(|dir| dir.flatten().count())
        .unwrap_or(0)
}

fn exports(deps: &WebDeps) -> usize {
    std::fs::read_dir(deps.config.output_folder())
        .map(|dir| dir.flatten().filter(|entry| entry.path().is_file()).count())
        .unwrap_or(0)
}

const TWO_NOTES: &[(&str, &str, &[u8])] = &[("files", "a.pdf", b"a"), ("files", "b.pdf", b"b")];

#[tokio::test]
async fn stop_kills_the_note_reading_in_the_middle_and_the_next_one_completes() {
    let (_root, mut deps) = deps(false);
    let mut probe = Probe::new();
    deps.readers = Some(probe.pool());
    let app = router_with(deps.clone());
    let (_, started) = send(&app, upload("/api/process/start", TWO_NOTES)).await;
    let job_id = started["job_id"].as_str().unwrap().to_string();
    probe.wait_reading().await;

    let stopped = Instant::now();
    post(&app, &format!("/api/process/cancel/{job_id}")).await;
    let job = finished(&deps.jobs, &job_id).await;

    assert!(stopped.elapsed() < STOP_LIMIT);
    assert_eq!(job.status, JobStatus::Cancelled);
    assert_eq!(job.message, CANCELLED_MESSAGE);
    assert_eq!(job.failed_files, 0);
    probe.assert_gone();
    assert_eq!(deps.readers.as_ref().unwrap().idle(), 0);
    assert!(!deps.readers.as_ref().unwrap().stuck());
    assert_eq!(exports(&deps), 0);
    assert_eq!(entries(&deps.config.stats_folder()), 0);
    assert!(!deps.config.jobs_folder().join(&job_id).exists());

    // Com o leitor de verdade, o processamento seguinte termina.
    deps.readers = Some(real_pool());
    let app = router_with(deps.clone());
    let (status, _) = send(&app, upload("/api/process", TWO_NOTES)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(deps.jobs.current().unwrap().status, JobStatus::Completed);
}

#[tokio::test]
async fn stop_kills_the_image_reading_in_the_middle() {
    let (_root, mut deps) = deps(false);
    let mut probe = Probe::new();
    deps.readers = Some(probe.pool());
    let app = router_with(deps.clone());
    let image = png();
    let request = upload("/api/process-image/start", &[("file", "a.png", &image)]);
    let (_, started) = send(&app, request).await;
    let job_id = started["job_id"].as_str().unwrap();
    probe.wait_reading().await;

    let stopped = Instant::now();
    post(&app, &format!("/api/process/cancel/{job_id}")).await;
    let job = finished(&deps.jobs, job_id).await;

    assert!(stopped.elapsed() < STOP_LIMIT);
    assert_eq!(job.status, JobStatus::Cancelled);
    assert!(job.result.is_none());
    probe.assert_gone();
}

#[tokio::test]
async fn reboot_kills_the_reading_before_acting() {
    let (_root, mut deps) = deps(true);
    let mut probe = Probe::new();
    let pool = probe.pool();
    deps.readers = Some(Arc::clone(&pool));
    let (acted, action) = std::sync::mpsc::channel();
    deps.system_runner = Arc::new(move |_| {
        acted.send(()).unwrap();
        Ok(())
    });
    let app = router_with(deps.clone());
    let input = deps.config.input_folder();
    std::fs::create_dir_all(&input).unwrap();
    for name in ["a.pdf", "b.pdf"] {
        std::fs::write(input.join(name), b"x").unwrap();
    }
    let (_, started) = send(&app, upload("/api/process/input/start", &[])).await;
    probe.wait_reading().await;

    post(&app, "/api/system/reboot").await;

    action.recv_timeout(STOP_LIMIT).expect("não agiu a tempo");
    let job = deps.jobs.get(started["job_id"].as_str().unwrap()).unwrap();
    assert_eq!(job.status, JobStatus::Cancelled);
    probe.assert_gone();
    assert!(input.join("a.pdf").is_file());
}

#[tokio::test]
async fn stop_kills_every_parallel_reading_and_counts_none() {
    let (_root, deps) = deps(false);
    let input = deps.config.input_folder();
    std::fs::create_dir_all(&input).unwrap();
    for name in ["a.pdf", "b.pdf", "c.pdf"] {
        std::fs::write(input.join(name), b"x").unwrap();
    }
    let mut probe = Probe::new();
    let stop = Arc::new(AtomicBool::new(false));
    let stopping = {
        let stop = Arc::clone(&stop);
        Arc::new(move || stop.load(Ordering::SeqCst))
    };
    let control = ReadControl {
        job_id: "paralelo".into(),
        stop_requested: stopping.clone(),
        begin_commit: {
            let stop = Arc::clone(&stop);
            Arc::new(move || !stop.load(Ordering::SeqCst))
        },
        reader: Some(probe.pool().file_reader(stopping)),
    };
    let config = deps.config.clone();
    let reading = std::thread::spawn(move || {
        process_path(&config, &input, None, "name", true, None, Some(control))
    });
    probe.wait_reading().await;
    probe.wait_reading().await;

    stop.store(true, Ordering::SeqCst);
    let operations = reading.join().unwrap();

    assert!(operations.is_empty());
    probe.assert_gone();
    let parts = deps.config.jobs_folder().join("paralelo").join("parts");
    assert_eq!(entries(&parts), 0);
    assert_eq!(entries(&deps.config.stats_folder()), 0);
}

/// O executável da aplicação no modo leitor.
fn real_pool() -> Arc<ReaderPool> {
    Arc::new(ReaderPool::new(
        PathBuf::from(env!("CARGO_BIN_EXE_webapp")),
        vec![READER_FLAG.into()],
        Vec::new(),
    ))
}

fn file_task(path: PathBuf) -> Task {
    let name = path.file_name().unwrap().to_string_lossy().to_string();
    Task {
        kind: TaskKind::File { path },
        name,
        mtime: 0.0,
        ctime: 0.0,
    }
}

#[test]
fn the_real_reader_gives_the_same_result_as_reading_here_and_is_reused() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("Clear 2025 12.pdf");
    common::write_sample_pdf(
        &path,
        "04/12/2025",
        "1-BOVESPA C FRACIONARIO PETROBRAS ON 10 12,34 123,40 D",
    );
    let zip_path = root.path().join("notas.zip");
    let mut zip = zip::ZipWriter::new(std::fs::File::create(&zip_path).unwrap());
    zip.start_file("dentro.pdf", zip::write::SimpleFileOptions::default())
        .unwrap();
    zip.write_all(&std::fs::read(&path).unwrap()).unwrap();
    zip.finish().unwrap();
    let in_zip = Task {
        kind: TaskKind::ZipEntry {
            zip: zip_path,
            name: "dentro.pdf".into(),
        },
        name: "dentro.pdf".into(),
        mtime: 0.0,
        ctime: 0.0,
    };
    let config = Config::load();
    let pool = real_pool();

    for task in [file_task(path), in_zip] {
        let (local, local_metrics) = read_task(&config, &task);
        let (remote, metrics) = pool.read_task(&config, &task, &|| false).unwrap();
        assert_eq!(remote, local);
        assert_eq!(metrics.status, local_metrics.status);
        assert_eq!(metrics.page_count, local_metrics.page_count);
    }
    assert_eq!(pool.idle(), 1);

    // A falha de leitura de imagem chega com o motivo, como no próprio processo.
    let error = pool.read_image(b"nada", None, &|| false).unwrap();
    assert!(error.unwrap_err().starts_with("Imagem inválida"));
    assert!(pool.read_image(b"nada", None, &|| true).is_none());
    pool.close_all();
    assert_eq!(pool.idle(), 0);
}

#[test]
fn a_reader_that_dies_or_cannot_start_is_reported() {
    let config = Config::load();
    let task = file_task(PathBuf::from("a.pdf"));
    // `--help` faz o executável de testes sair sem responder.
    let quits = ReaderPool::new(
        std::env::current_exe().unwrap(),
        vec!["--help".into()],
        Vec::new(),
    );
    let missing = ReaderPool::new(PathBuf::from("nao-existe"), Vec::new(), Vec::new());
    for pool in [quits, missing] {
        let (operations, metrics) = pool.read_task(&config, &task, &|| false).unwrap();
        assert!(operations.is_empty());
        assert_eq!(metrics.status, "error");
        assert!(metrics.error.unwrap().starts_with(DIED_MESSAGE));
        assert_eq!(pool.idle(), 0);
    }
    assert!(ReaderPool::for_current_exe().is_ok());
}

#[test]
fn the_reader_loop_ends_on_a_bad_or_truncated_request() {
    for request in [
        "lixo\n",
        "{\"Image\":{\"length\":9,\"payment_date\":null}}\nabc",
        "",
    ] {
        let mut output = Vec::new();
        serve(request.as_bytes(), &mut output);
        assert!(output.is_empty(), "{request:?}");
    }
    let mut output = Vec::new();
    let request = "{\"Image\":{\"length\":4,\"payment_date\":null}}\nnada";
    serve(request.as_bytes(), &mut output);
    let answer = String::from_utf8(output).unwrap();
    assert!(answer.starts_with("@leitor "), "{answer}");
    assert!(answer.contains("Imagem inválida"), "{answer}");
}
