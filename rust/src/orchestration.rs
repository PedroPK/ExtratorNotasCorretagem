//! Processamento paralelo local com parciais em disco e reducer.

use crate::config::Config;
use crate::dedup::deduplicar_operacoes_sobrepostas;
use crate::extract::{process_pdf_bytes, process_pdf_path};
use crate::flags::orchestration_workers;
use crate::listing::{montar_tarefas, read_zip_entry, Task, TaskKind};
use crate::model::Operation;
use crate::stats::{build_execution_stats, finalize_execution_stats, write_execution_stats};
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;

#[derive(Debug, Clone, Serialize, Deserialize)]
struct Partial {
    index: usize,
    file_name: String,
    origin: String,
    status: String,
    error: Option<String>,
    operations: Vec<Operation>,
}

pub fn process_path_parallel(
    config: &Config,
    path: &Path,
    year_filter: Option<i32>,
    sort_by: &str,
    progress: Option<Arc<dyn Fn(serde_json::Value) + Send + Sync>>,
    should_stop: Option<Arc<AtomicBool>>,
) -> Vec<Operation> {
    let mut stats = build_execution_stats(&path.to_string_lossy(), year_filter, sort_by);
    stats.execution_mode = "orchestrated".into();
    let workers = orchestration_workers(config);
    stats.worker_count = Some(workers as i64);
    let batch = montar_tarefas(path, year_filter, sort_by);
    stats.input_path = batch.path.to_string_lossy().to_string();
    stats.totals.estimated_pdfs = batch.estimated as i64;
    if batch.error.is_some() {
        finalize_execution_stats(&mut stats, "completed");
        let _ = write_execution_stats(config, &stats);
        return Vec::new();
    }

    let job_id = uuid::Uuid::new_v4().simple().to_string();
    let job_dir = config.jobs_folder().join(&job_id);
    let _ = fs::create_dir_all(job_dir.join("parts"));

    let tasks: Vec<(usize, Task)> = batch.tasks.into_iter().enumerate().collect();
    let total = tasks.len();
    let queue = Arc::new(Mutex::new(tasks));
    let partials = Arc::new(Mutex::new(Vec::<Partial>::new()));
    let processed = Arc::new(Mutex::new(0i64));
    let failed = Arc::new(Mutex::new(0i64));
    let config = Arc::new(config.clone());

    if let Some(callback) = &progress {
        callback(serde_json::json!({"stage":"started","current_file":"","processed_files":0,"failed_files":0,"total_files":total,"workers": workers}));
    }

    let mut handles = Vec::new();
    let worker_count = workers.min(total.max(1));
    for _ in 0..worker_count {
        let queue = Arc::clone(&queue);
        let partials = Arc::clone(&partials);
        let processed = Arc::clone(&processed);
        let failed = Arc::clone(&failed);
        let config = Arc::clone(&config);
        let job_dir = job_dir.clone();
        let progress = progress.clone();
        let should_stop = should_stop.clone();
        handles.push(thread::spawn(move || loop {
            if should_stop.as_ref().map(|flag| flag.load(Ordering::SeqCst)).unwrap_or(false) {
                break;
            }
            let next = {
                let mut guard = queue.lock().unwrap();
                guard.pop()
            };
            let Some((index, task)) = next else { break };
            let origin = match &task.kind {
                TaskKind::File { path } => path.to_string_lossy().to_string(),
                TaskKind::ZipEntry { zip, name } => format!("{}::{name}", zip.display()),
            };
            let (operations, metrics) = match &task.kind {
                TaskKind::File { path } => process_pdf_path(&config, path, Some(&origin)),
                TaskKind::ZipEntry { zip, name } => match read_zip_entry(zip, name) {
                    Ok(bytes) => process_pdf_bytes(&config, &bytes, &task.name, &origin),
                    Err(error) => (
                        Vec::new(),
                        crate::model::FileMetrics {
                            file_name: task.name.clone(),
                            status: "error".into(),
                            page_count: 0,
                            records_extracted: 0,
                            elapsed_seconds: 0.0,
                            avg_seconds_per_page: 0.0,
                            avg_seconds_per_record: 0.0,
                            pages: vec![],
                            error: Some(error.to_string()),
                        },
                    ),
                },
            };
            let status = if metrics.status == "error" { "error" } else if operations.is_empty() { "warning" } else { "success" };
            let partial = Partial {
                index,
                file_name: task.name.clone(),
                origin,
                status: status.into(),
                error: metrics.error.clone(),
                operations,
            };
            let dest = job_dir.join("parts").join(format!("{index:04}.json"));
            let _ = fs::write(dest, serde_json::to_string_pretty(&partial).unwrap_or_default());
            if status == "error" {
                *failed.lock().unwrap() += 1;
            } else {
                *processed.lock().unwrap() += 1;
            }
            if let Some(callback) = &progress {
                callback(serde_json::json!({
                    "stage": if status == "error" { "error" } else { "processed" },
                    "current_file": task.name,
                    "processed_files": *processed.lock().unwrap(),
                    "failed_files": *failed.lock().unwrap(),
                    "total_files": total,
                    "workers": worker_count,
                }));
            }
            partials.lock().unwrap().push(partial);
        }));
    }
    for handle in handles {
        let _ = handle.join();
    }

    let mut collected_partials = partials.lock().unwrap().clone();
    collected_partials.sort_by_key(|partial| partial.index);
    let mut collected = Vec::new();
    for partial in &collected_partials {
        collected.extend(partial.operations.clone());
    }
    let bruto = collected.len();
    let reconciled = deduplicar_operacoes_sobrepostas(&collected);
    stats.totals.processed_files = *processed.lock().unwrap();
    stats.totals.failed_files = *failed.lock().unwrap();
    stats.totals.ignored_files = batch.ignored as i64;
    stats.totals.records_extracted = reconciled.len() as i64;
    stats.totals.records_discarded_overlap = (bruto - reconciled.len()) as i64;
    let cancelled = should_stop.as_ref().map(|flag| flag.load(Ordering::SeqCst)).unwrap_or(false);
    finalize_execution_stats(&mut stats, if cancelled { "cancelled" } else { "completed" });
    let _ = write_execution_stats(&config, &stats);
    if let Some(callback) = &progress {
        callback(serde_json::json!({"stage":"finished","current_file":"","processed_files": stats.totals.processed_files,"failed_files": stats.totals.failed_files,"total_files": total}));
    }
    reconciled
}
