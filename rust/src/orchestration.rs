//! Processamento paralelo local com parciais em disco e reducer.

use crate::config::Config;
use crate::dedup::deduplicar_operacoes_sobrepostas;
use crate::flags::orchestration_workers;
use crate::listing::{montar_tarefas, Task, TaskKind};
use crate::model::Operation;
use crate::pipeline::{committed, read_isolated, ReadControl, INTERRUPTED};
use crate::stats::{build_execution_stats, finalize_execution_stats, write_execution_stats};
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;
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

struct ProgressState {
    workers: Vec<Option<(String, String)>>,
    processed: i64,
    failed: i64,
}

impl ProgressState {
    fn notify(
        &self,
        callback: &Option<Arc<dyn Fn(serde_json::Value) + Send + Sync>>,
        stage: &str,
        current: &str,
        total: usize,
    ) {
        if let Some(callback) = callback {
            let states: Vec<_> = self
                .workers
                .iter()
                .enumerate()
                .map(|(index, active)| {
                    serde_json::json!({
                        "id": index + 1,
                        "file": active.as_ref().map(|(file, _)| file),
                        "origin": active.as_ref().map(|(_, origin)| origin),
                    })
                })
                .collect();
            let active: Vec<_> = self
                .workers
                .iter()
                .filter_map(|worker| worker.as_ref().map(|(file, _)| file))
                .collect();
            callback(serde_json::json!({
                "stage": stage,
                "current_file": current,
                "processed_files": self.processed,
                "failed_files": self.failed,
                "total_files": total,
                "workers": self.workers.len(),
                "active_files": active,
                "worker_states": states,
            }));
        }
    }
}

pub fn process_path_parallel(
    config: &Config,
    path: &Path,
    year_filter: Option<i32>,
    sort_by: &str,
    progress: Option<Arc<dyn Fn(serde_json::Value) + Send + Sync>>,
    control: Option<ReadControl>,
) -> Vec<Operation> {
    let mut stats = build_execution_stats(&path.to_string_lossy(), year_filter, sort_by);
    stats.execution_mode = "orchestrated".into();
    let workers = orchestration_workers(config);
    stats.worker_count = Some(workers as i64);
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

    let job_id = control
        .as_ref()
        .map(|control| control.job_id.clone())
        .unwrap_or_else(|| uuid::Uuid::new_v4().simple().to_string());
    let job_dir = config.jobs_folder().join(&job_id);
    let _ = fs::create_dir_all(job_dir.join("parts"));

    let tasks: Vec<(usize, Task)> = batch.tasks.into_iter().enumerate().collect();
    let total = tasks.len();
    let queue = Arc::new(Mutex::new(tasks));
    let partials = Arc::new(Mutex::new(Vec::<Partial>::new()));
    let worker_count = workers.min(total);
    let state = Arc::new(Mutex::new(ProgressState {
        workers: vec![None; worker_count],
        processed: 0,
        failed: 0,
    }));
    let config = Arc::new(config.clone());

    state
        .lock()
        .unwrap()
        .notify(&progress, "started", "", total);

    let mut handles = Vec::new();
    for worker_index in 0..worker_count {
        let queue = Arc::clone(&queue);
        let partials = Arc::clone(&partials);
        let state = Arc::clone(&state);
        let config = Arc::clone(&config);
        let job_dir = job_dir.clone();
        let progress = progress.clone();
        let control = control.clone();
        let worker = move || loop {
            if control
                .as_ref()
                .is_some_and(|control| (control.stop_requested)())
            {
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
            {
                let mut state = state.lock().unwrap();
                state.workers[worker_index] = Some((task.name.clone(), origin.clone()));
                state.notify(&progress, "processing", &task.name, total);
            }
            let (operations, metrics) = read_isolated(&config, &task, &control);
            if metrics.status == INTERRUPTED {
                break;
            }
            let status = if metrics.status == "error" {
                "error"
            } else if operations.is_empty() {
                "warning"
            } else {
                "success"
            };
            let partial = Partial {
                index,
                file_name: task.name.clone(),
                origin,
                status: status.into(),
                error: metrics.error.clone(),
                operations,
            };
            let dest = job_dir.join("parts").join(format!("{index:04}.json"));
            let _ = fs::write(
                dest,
                serde_json::to_string_pretty(&partial).unwrap_or_default(),
            );
            {
                let mut state = state.lock().unwrap();
                state.workers[worker_index] = None;
                if status == "error" {
                    state.failed += 1;
                } else {
                    state.processed += 1;
                }
                let stage = if status == "error" {
                    "error"
                } else {
                    "processed"
                };
                state.notify(&progress, stage, &task.name, total);
            }
            partials.lock().unwrap().push(partial);
        };
        match thread::Builder::new().spawn(worker) {
            Ok(handle) => handles.push(handle),
            // Segue com os workers que já subiram.
            Err(error) if !handles.is_empty() => {
                eprintln!("Não foi possível iniciar mais um worker: {error}");
                break;
            }
            Err(error) => panic!("Não foi possível iniciar a leitura: {error}"),
        }
    }
    let mut worker_panic = None;
    for handle in handles {
        if let Err(panic) = handle.join() {
            worker_panic = Some(panic);
        }
    }
    // A leitura de cada arquivo já é isolada. Um pânico fora dela, num
    // processamento controlado, vira falha do job.
    if control.is_some() {
        if let Some(panic) = worker_panic {
            std::panic::resume_unwind(panic);
        }
    }
    if !committed(&control) {
        return Vec::new();
    }

    let mut collected_partials = partials.lock().unwrap().clone();
    collected_partials.sort_by_key(|partial| partial.index);
    let mut collected = Vec::new();
    for partial in &collected_partials {
        collected.extend(partial.operations.clone());
    }
    let bruto = collected.len();
    let reconciled = deduplicar_operacoes_sobrepostas(&collected);
    let state = state.lock().unwrap();
    stats.totals.processed_files = state.processed;
    stats.totals.failed_files = state.failed;
    stats.totals.ignored_files = batch.ignored as i64;
    stats.totals.records_extracted = reconciled.len() as i64;
    stats.totals.records_discarded_overlap = (bruto - reconciled.len()) as i64;
    finalize_execution_stats(&mut stats, "completed");
    let _ = write_execution_stats(&config, &stats);
    state.notify(&progress, "finished", "", total);
    reconciled
}
