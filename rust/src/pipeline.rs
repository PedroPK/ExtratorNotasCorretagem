//! Laço sequencial de extração, com a mesma reconciliação do caminho paralelo.

use crate::config::Config;
use crate::dedup::{deduplicar_operacoes_sobrepostas, filter_by_ticker as filter_ops};
use crate::extract::{process_pdf_bytes, process_pdf_path};
use crate::listing::{montar_tarefas, read_zip_entry, Task, TaskKind};
use crate::model::{FileMetrics, Operation};
use crate::orchestration::process_path_parallel;
use crate::stats::{build_execution_stats, finalize_execution_stats, write_execution_stats};
use std::any::Any;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::path::Path;
use std::sync::Arc;

/// Status das métricas de uma leitura encerrada pela parada.
pub const INTERRUPTED: &str = "interrupted";

/// Leitura de um arquivo. Pode ser substituída nos testes.
pub type FileReader = Arc<dyn Fn(&Config, &Task) -> (Vec<Operation>, FileMetrics) + Send + Sync>;

/// Controle de um processamento que pode ser interrompido. A linha de comando
/// não usa.
#[derive(Clone)]
pub struct ReadControl {
    /// Também é o nome da pasta de parciais do processamento paralelo.
    pub job_id: String,
    /// Consultado antes de iniciar cada arquivo.
    pub stop_requested: Arc<dyn Fn() -> bool + Send + Sync>,
    /// Ponto sem volta: falso quando a parada foi pedida.
    pub begin_commit: Arc<dyn Fn() -> bool + Send + Sync>,
    pub reader: Option<FileReader>,
}

pub fn filter_by_ticker(operations: Vec<Operation>, ticker: Option<&str>) -> Vec<Operation> {
    filter_ops(operations, ticker)
}

/// Leitura padrão de um PDF avulso ou dentro de um ZIP.
pub fn read_task(config: &Config, task: &Task) -> (Vec<Operation>, FileMetrics) {
    match &task.kind {
        TaskKind::File { path } => process_pdf_path(config, path, Some(&path.to_string_lossy())),
        TaskKind::ZipEntry { zip, name } => match read_zip_entry(zip, name) {
            Ok(bytes) => process_pdf_bytes(
                config,
                &bytes,
                &task.name,
                &format!("{}::{name}", zip.display()),
            ),
            Err(error) => failed_file(task, error.to_string()),
        },
    }
}

fn failed_file(task: &Task, error: String) -> (Vec<Operation>, FileMetrics) {
    (
        Vec::new(),
        FileMetrics {
            file_name: task.name.clone(),
            status: "error".into(),
            page_count: 0,
            records_extracted: 0,
            elapsed_seconds: 0.0,
            avg_seconds_per_page: 0.0,
            avg_seconds_per_record: 0.0,
            pages: vec![],
            error: Some(error),
        },
    )
}

/// Lê um arquivo; um pânico na leitura perde só esse arquivo, como no Python.
pub(crate) fn read_isolated(
    config: &Config,
    task: &Task,
    control: &Option<ReadControl>,
) -> (Vec<Operation>, FileMetrics) {
    catch_unwind(AssertUnwindSafe(|| {
        match control.as_ref().and_then(|c| c.reader.as_ref()) {
            Some(reader) => reader(config, task),
            None => read_task(config, task),
        }
    }))
    .unwrap_or_else(|panic| {
        let reason = panic_text(panic.as_ref());
        eprintln!("Falha na leitura de {}: {reason}", task.name);
        failed_file(task, reason)
    })
}

/// Texto de um pânico capturado.
pub(crate) fn panic_text(panic: &(dyn Any + Send)) -> String {
    panic
        .downcast_ref::<&str>()
        .map(|text| text.to_string())
        .or_else(|| panic.downcast_ref::<String>().cloned())
        .unwrap_or_else(|| "causa desconhecida".into())
}

/// Lê um PDF, um ZIP ou uma pasta. Com `control`, um processamento interrompido
/// devolve vazio e não grava estatística.
pub fn process_path(
    config: &Config,
    path: &Path,
    year_filter: Option<i32>,
    sort_by: &str,
    parallel: bool,
    progress: Option<Arc<dyn Fn(serde_json::Value) + Send + Sync>>,
    control: Option<ReadControl>,
) -> Vec<Operation> {
    if parallel {
        process_path_parallel(config, path, year_filter, sort_by, progress, control)
    } else {
        process_path_sequential(config, path, year_filter, sort_by, progress, control)
    }
}

pub fn process_path_sequential(
    config: &Config,
    path: &Path,
    year_filter: Option<i32>,
    sort_by: &str,
    progress: Option<Arc<dyn Fn(serde_json::Value) + Send + Sync>>,
    control: Option<ReadControl>,
) -> Vec<Operation> {
    let mut stats = build_execution_stats(&path.to_string_lossy(), year_filter, sort_by);
    stats.execution_mode = "sequential".into();
    stats.worker_count = Some(1);
    let batch = montar_tarefas(path, year_filter, sort_by);
    stats.input_path = batch.path.to_string_lossy().to_string();
    stats.totals.estimated_pdfs = batch.estimated as i64;
    if batch.error.is_some() {
        if committed(&control) {
            finalize_execution_stats(&mut stats, "completed");
            let _ = write_execution_stats(config, &stats);
        }
        return Vec::new();
    }

    let mut collected = Vec::new();
    let mut processed = 0i64;
    let mut failed = 0i64;
    notify(&progress, "", "started", 0, 0, batch.tasks.len());

    for task in &batch.tasks {
        if control
            .as_ref()
            .is_some_and(|control| (control.stop_requested)())
        {
            break;
        }
        notify(
            &progress,
            &task.name,
            "processing",
            processed,
            failed,
            batch.tasks.len(),
        );
        let result = read_isolated(config, task, &control);
        if result.1.status == INTERRUPTED {
            break;
        }
        if result.1.status == "error" {
            failed += 1;
            notify(
                &progress,
                &task.name,
                "error",
                processed,
                failed,
                batch.tasks.len(),
            );
        } else {
            processed += 1;
            collected.extend(result.0);
            notify(
                &progress,
                &task.name,
                "processed",
                processed,
                failed,
                batch.tasks.len(),
            );
        }
        stats.files.push(result.1);
    }

    if !committed(&control) {
        return Vec::new();
    }
    let bruto = collected.len();
    let reconciled = deduplicar_operacoes_sobrepostas(&collected);
    stats.totals.processed_files = processed;
    stats.totals.failed_files = failed;
    stats.totals.ignored_files = batch.ignored as i64;
    stats.totals.pages_processed = stats.files.iter().map(|file| file.page_count).sum();
    stats.totals.records_extracted = reconciled.len() as i64;
    stats.totals.records_discarded_overlap = (bruto - reconciled.len()) as i64;
    finalize_execution_stats(&mut stats, "completed");
    let _ = write_execution_stats(config, &stats);
    notify(
        &progress,
        "",
        "finished",
        processed,
        failed,
        batch.tasks.len(),
    );
    reconciled
}

/// Passa pelo ponto sem volta antes de gravar. Sem `control`, sempre segue.
pub(crate) fn committed(control: &Option<ReadControl>) -> bool {
    control
        .as_ref()
        .is_none_or(|control| (control.begin_commit)())
}

fn notify(
    progress: &Option<Arc<dyn Fn(serde_json::Value) + Send + Sync>>,
    current: &str,
    stage: &str,
    processed: i64,
    failed: i64,
    total: usize,
) {
    if let Some(callback) = progress {
        let active = stage == "processing";
        let workers = usize::from(total > 0);
        callback(serde_json::json!({
            "stage": stage,
            "current_file": current,
            "processed_files": processed,
            "failed_files": failed,
            "total_files": total,
            "workers": workers,
            "active_files": if active { vec![current] } else { vec![] },
            "worker_states": if workers > 0 {
                vec![serde_json::json!({
                    "id": 1,
                    "file": if active { Some(current) } else { None },
                    "origin": null,
                })]
            } else {
                vec![]
            },
        }));
    }
}
