//! Gravação e leitura do JSON de execução.

use crate::config::Config;
use crate::model::{ExecutionStats, ExecutionTotals};
use chrono::Local;
use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};

pub fn round_metric(value: f64) -> f64 {
    (value * 10000.0).round() / 10000.0
}

pub fn build_execution_stats(input_path: &str, year_filter: Option<i32>, sort_by: &str) -> ExecutionStats {
    let started = Local::now();
    ExecutionStats {
        execution_id: started.format("%Y%m%d_%H%M%S_%f").to_string(),
        started_at: started.format("%Y-%m-%dT%H:%M:%S%.6f").to_string(),
        finished_at: None,
        input_path: input_path.to_string(),
        year_filter,
        sort_by: sort_by.to_string(),
        status: "running".to_string(),
        execution_mode: "sequential".to_string(),
        worker_count: Some(1),
        implementation: "rust".to_string(),
        totals: ExecutionTotals::default(),
        files: Vec::new(),
        error: None,
    }
}

pub fn finalize_execution_stats(stats: &mut ExecutionStats, status: &str) {
    let finished = Local::now();
    let started = chrono::NaiveDateTime::parse_from_str(&stats.started_at, "%Y-%m-%dT%H:%M:%S%.6f")
        .ok()
        .and_then(|naive| naive.and_local_timezone(Local).single())
        .unwrap_or(finished);
    let elapsed = (finished - started).num_milliseconds() as f64 / 1000.0;
    let processed = stats.totals.processed_files;
    let pages = stats.totals.pages_processed;
    let records = stats.totals.records_extracted;
    stats.totals.elapsed_seconds = round_metric(elapsed);
    stats.totals.avg_seconds_per_pdf = round_metric(if processed > 0 { elapsed / processed as f64 } else { 0.0 });
    stats.totals.avg_seconds_per_page = round_metric(if pages > 0 { elapsed / pages as f64 } else { 0.0 });
    stats.totals.avg_records_per_pdf = round_metric(if processed > 0 { records as f64 / processed as f64 } else { 0.0 });
    stats.totals.avg_seconds_per_record = round_metric(if records > 0 { elapsed / records as f64 } else { 0.0 });
    stats.status = status.to_string();
    stats.finished_at = Some(finished.format("%Y-%m-%dT%H:%M:%S%.6f").to_string());
    stats.implementation = "rust".to_string();
}

pub fn write_execution_stats(config: &Config, stats: &ExecutionStats) -> std::io::Result<PathBuf> {
    let folder = config.stats_folder();
    fs::create_dir_all(&folder)?;
    let path = folder.join(format!("execucao_{}.json", stats.execution_id));
    fs::write(&path, serde_json::to_string_pretty(stats).unwrap_or_else(|_| "{}".into()))?;
    Ok(path)
}

pub fn load_execution_stats_file(path: &Path) -> std::io::Result<Value> {
    let content = fs::read_to_string(path)?;
    let mut payload: Value = serde_json::from_str(&content).unwrap_or(Value::Null);
    if let Some(object) = payload.as_object_mut() {
        object.insert(
            "stats_file".to_string(),
            Value::String(path.file_name().unwrap_or_default().to_string_lossy().to_string()),
        );
    }
    Ok(payload)
}

pub fn list_execution_history(config: &Config, limit: Option<usize>) -> Vec<Value> {
    let folder = config.stats_folder();
    let mut files: Vec<PathBuf> = fs::read_dir(&folder)
        .into_iter()
        .flatten()
        .flatten()
        .map(|entry| entry.path())
        .filter(|path| {
            path.file_name()
                .and_then(|name| name.to_str())
                .map(|name| name.starts_with("execucao_") && name.ends_with(".json"))
                .unwrap_or(false)
        })
        .collect();
    files.sort();
    files.reverse();
    let mut history = Vec::new();
    for path in files {
        if let Ok(payload) = load_execution_stats_file(&path) {
            history.push(payload);
        }
    }
    history.sort_by(|a, b| {
        let left = b.get("started_at").and_then(Value::as_str).unwrap_or("");
        let right = a.get("started_at").and_then(Value::as_str).unwrap_or("");
        left.cmp(right)
    });
    if let Some(limit) = limit {
        history.truncate(limit);
    }
    history
}

fn safe_float(value: Option<&Value>) -> f64 {
    value.and_then(Value::as_f64).or_else(|| value.and_then(Value::as_i64).map(|v| v as f64)).unwrap_or(0.0)
}

fn safe_int(value: Option<&Value>) -> i64 {
    value.and_then(Value::as_i64).or_else(|| value.and_then(Value::as_f64).map(|v| v as i64)).unwrap_or(0)
}

pub fn build_history_payload(config: &Config, limit: usize) -> Value {
    let history = list_execution_history(config, Some(limit));
    let total_runs = history.len() as f64;
    let completed = history.iter().filter(|run| run.get("status").and_then(Value::as_str) == Some("completed")).count();
    let totals: Vec<&Value> = history.iter().map(|run| run.get("totals").unwrap_or(&Value::Null)).collect();
    let total_files: i64 = totals.iter().map(|t| safe_int(t.get("processed_files"))).sum();
    let total_records: i64 = totals.iter().map(|t| safe_int(t.get("records_extracted"))).sum();
    let total_pages: i64 = totals.iter().map(|t| safe_int(t.get("pages_processed"))).sum();
    let total_elapsed: f64 = totals.iter().map(|t| safe_float(t.get("elapsed_seconds"))).sum();
    let avg = |sum: f64| if total_runs > 0.0 { round_metric(sum / total_runs) } else { 0.0 };

    let runs: Vec<Value> = history
        .iter()
        .map(|run| {
            let totals = run.get("totals").unwrap_or(&Value::Null);
            serde_json::json!({
                "execution_id": run.get("execution_id"),
                "started_at": run.get("started_at"),
                "finished_at": run.get("finished_at"),
                "status": run.get("status"),
                "execution_mode": run.get("execution_mode"),
                "worker_count": run.get("worker_count"),
                "implementation": run.get("implementation"),
                "year_filter": run.get("year_filter"),
                "sort_by": run.get("sort_by"),
                "input_path": run.get("input_path"),
                "stats_file": run.get("stats_file"),
                "processed_files": safe_int(totals.get("processed_files")),
                "failed_files": safe_int(totals.get("failed_files")),
                "ignored_files": safe_int(totals.get("ignored_files")),
                "pages_processed": safe_int(totals.get("pages_processed")),
                "records_extracted": safe_int(totals.get("records_extracted")),
                "elapsed_seconds": safe_float(totals.get("elapsed_seconds")),
                "avg_seconds_per_pdf": safe_float(totals.get("avg_seconds_per_pdf")),
                "avg_seconds_per_page": safe_float(totals.get("avg_seconds_per_page")),
                "avg_seconds_per_record": safe_float(totals.get("avg_seconds_per_record")),
                "avg_records_per_pdf": safe_float(totals.get("avg_records_per_pdf")),
            })
        })
        .collect();

    serde_json::json!({
        "summary": {
            "total_runs": history.len(),
            "completed_runs": completed,
            "failed_or_cancelled_runs": history.len() - completed,
            "total_files": total_files,
            "total_records": total_records,
            "total_pages": total_pages,
            "avg_elapsed_seconds": avg(total_elapsed),
            "avg_files_per_run": avg(total_files as f64),
            "avg_records_per_run": avg(total_records as f64),
            "avg_seconds_per_pdf": avg(totals.iter().map(|t| safe_float(t.get("avg_seconds_per_pdf"))).sum()),
            "avg_seconds_per_page": avg(totals.iter().map(|t| safe_float(t.get("avg_seconds_per_page"))).sum()),
            "avg_seconds_per_record": avg(totals.iter().map(|t| safe_float(t.get("avg_seconds_per_record"))).sum()),
        },
        "runs": runs,
    })
}
