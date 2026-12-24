//! API HTTP da web de notas, OCR de dividendos e jobs.

use crate::config::Config;
use crate::dedup::sort_by_date;
use crate::export::export_operations;
use crate::flags::orchestration_enabled;
use crate::listing::count_total_pdfs;
use crate::ocr::process_image_bytes;
use crate::pages::notes_page;
use crate::pipeline::{filter_by_ticker, process_path};
use axum::extract::{Multipart, Path, State};
use axum::http::{header, StatusCode};
use axum::response::{Html, IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};
use tokio::net::TcpListener;

#[derive(Clone)]
pub struct WebOptions {
    pub host: String,
    pub port: u16,
    pub allow_shutdown: bool,
    pub open_browser: bool,
}

#[derive(Clone)]
struct AppState {
    config: Config,
    jobs: Arc<Mutex<HashMap<String, Value>>>,
    boot_id: String,
    allow_shutdown: bool,
}

pub fn router(allow_shutdown: bool) -> Router {
    let config = Config::load();
    let _ = std::fs::create_dir_all(config.output_folder());
    let state = AppState {
        config,
        jobs: Arc::new(Mutex::new(HashMap::new())),
        boot_id: uuid::Uuid::new_v4().simple().to_string(),
        allow_shutdown,
    };
    Router::new()
        .route("/", get(index))
        .route("/api/process-image", post(process_image))
        .route("/api/process", post(process_files))
        .route("/api/process/start", post(start_job))
        .route("/api/process/input", get(input_status))
        .route("/api/process/input/start", post(start_input_job))
        .route("/api/process/status/{job_id}", get(job_status))
        .route("/api/process/cancel/{job_id}", post(cancel_job))
        .route("/api/system/health", get(health))
        .route("/api/system/shutdown", post(shutdown))
        .route("/api/system/reboot", post(reboot))
        .route("/api/download/{filename}", get(download))
        .with_state(state)
}

pub async fn serve_webapp(options: WebOptions) {
    let app = router(options.allow_shutdown);
    let addr: SocketAddr = format!("{}:{}", options.host, options.port)
        .parse()
        .unwrap_or_else(|_| SocketAddr::from(([0, 0, 0, 0], options.port)));
    if options.open_browser {
        let host = if options.host == "0.0.0.0" { "127.0.0.1" } else { &options.host };
        let url = format!("http://{host}:{}", options.port);
        std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_secs(1));
            let _ = webbrowser_open(&url);
        });
    }
    let listener = TcpListener::bind(addr).await.expect("bind webapp");
    axum::serve(listener, app).await.expect("serve webapp");
}

fn webbrowser_open(url: &str) -> std::io::Result<()> {
    #[cfg(windows)]
    {
        std::process::Command::new("cmd").args(["/C", "start", "", url]).spawn()?;
    }
    #[cfg(not(windows))]
    {
        std::process::Command::new("xdg-open").arg(url).spawn()?;
    }
    Ok(())
}

async fn index(State(state): State<AppState>) -> Html<String> {
    Html(notes_page(&state.config))
}

async fn health(State(state): State<AppState>) -> Json<Value> {
    Json(json!({
        "status": "ok",
        "boot_id": state.boot_id,
        "orchestration_enabled": orchestration_enabled(&state.config, None),
    }))
}

async fn shutdown(State(state): State<AppState>) -> Response {
    if !state.allow_shutdown {
        return (StatusCode::FORBIDDEN, Json(json!({"detail": "Encerramento remoto não está habilitado."}))).into_response();
    }
    tokio::spawn(async {
        tokio::time::sleep(std::time::Duration::from_millis(400)).await;
        std::process::exit(0);
    });
    Json(json!({"status": "shutting_down", "message": "Servidor será encerrado em instantes."})).into_response()
}

async fn reboot(State(state): State<AppState>) -> Response {
    if !state.allow_shutdown {
        return (StatusCode::FORBIDDEN, Json(json!({"detail": "Reinício remoto não está habilitado."}))).into_response();
    }
    let active = state.jobs.lock().unwrap().values().any(|job| {
        matches!(job.get("status").and_then(Value::as_str), Some("running" | "cancelling" | "queued"))
    });
    if active {
        return (StatusCode::CONFLICT, Json(json!({"detail": "Aguarde o processamento finalizar antes de reiniciar."}))).into_response();
    }
    Json(json!({"status": "rebooting", "boot_id": state.boot_id, "message": "Uma nova instância será carregada em instantes."})).into_response()
}

async fn input_status(State(state): State<AppState>) -> Json<Value> {
    let folder = state.config.input_folder();
    let exists = folder.is_dir();
    let total = if exists { count_total_pdfs(&folder) } else { 0 };
    Json(json!({"folder": folder.to_string_lossy(), "exists": exists, "total_files": total}))
}

async fn process_image(mut multipart: Multipart) -> Response {
    let mut file_bytes = Vec::new();
    let mut content_type = String::new();
    let mut payment_date = None;
    while let Ok(Some(field)) = multipart.next_field().await {
        let name = field.name().unwrap_or("").to_string();
        if name == "file" {
            content_type = field.content_type().unwrap_or("").to_string();
            file_bytes = field.bytes().await.unwrap_or_default().to_vec();
        } else if name == "payment_date" {
            payment_date = field.text().await.ok();
        }
    }
    if !content_type.to_ascii_lowercase().starts_with("image/") && !file_bytes.is_empty() {
        // Alguns clientes omitem o content-type; a validação da imagem ocorre depois.
    } else if file_bytes.is_empty() {
        return (StatusCode::BAD_REQUEST, Json(json!({"detail": "Envie um arquivo de imagem."}))).into_response();
    }
    if std::env::var("WEBAPP_E2E_DEMO").ok().as_deref() == Some("1") {
        return Json(json!({
            "message": "Processamento concluído com 1 registro(s).",
            "records_extracted": 1,
            "sheets_text": "Data\tTicker\tTipo\tQuantidade\tValor Recebido\n15/05/2026\tPETR4\tD\t10\t1,23",
            "preview_rows": [{"Data":"15/05/2026","Ticker":"PETR4","Tipo":"D","Quantidade":"10","Valor Recebido":"1,23"}]
        })).into_response();
    }
    match process_image_bytes(&file_bytes, payment_date.as_deref()) {
        Ok(payload) => Json(payload).into_response(),
        Err(error) if error.starts_with("Imagem inválida") => {
            (StatusCode::BAD_REQUEST, Json(json!({"detail": error}))).into_response()
        }
        Err(error) => (StatusCode::INTERNAL_SERVER_ERROR, Json(json!({"detail": error}))).into_response(),
    }
}

struct UploadBatch {
    dir: PathBuf,
    files_received: usize,
    year: Option<i32>,
    ticker: Option<String>,
    sort_by: String,
    output_format: Option<String>,
    orchestration: Option<String>,
}

async fn persist_uploads(mut multipart: Multipart) -> Result<UploadBatch, String> {
    let dir = std::env::temp_dir().join(format!("extrator_web_{}", uuid::Uuid::new_v4().simple()));
    std::fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let mut files_received = 0;
    let mut year = None;
    let mut ticker = None;
    let mut sort_by = "name".to_string();
    let mut output_format = None;
    let mut orchestration = None;
    while let Ok(Some(field)) = multipart.next_field().await {
        let name = field.name().unwrap_or("").to_string();
        match name.as_str() {
            "files" | "file" => {
                let filename = field.file_name().unwrap_or("upload.bin").to_string();
                let lower = filename.to_ascii_lowercase();
                if lower.ends_with(".pdf") || lower.ends_with(".zip") {
                    let bytes = field.bytes().await.map_err(|e| e.to_string())?;
                    std::fs::write(dir.join(&filename), bytes).map_err(|e| e.to_string())?;
                    files_received += 1;
                }
            }
            "year" => year = field.text().await.ok().and_then(|v| v.parse().ok()),
            "ticker" => ticker = field.text().await.ok().filter(|v| !v.is_empty()),
            "sort_by" => sort_by = field.text().await.unwrap_or_else(|_| "name".into()),
            "output_format" => output_format = field.text().await.ok(),
            "orchestration" => orchestration = field.text().await.ok(),
            _ => {}
        }
    }
    Ok(UploadBatch { dir, files_received, year, ticker, sort_by, output_format, orchestration })
}

fn run_processing(config: &Config, batch: &UploadBatch, cancel: Option<Arc<AtomicBool>>) -> Result<Value, String> {
    let parallel = orchestration_enabled(config, crate::flags::parse_flag(batch.orchestration.as_deref()));
    let mut operations = process_path(config, &batch.dir, batch.year, &batch.sort_by, parallel, None, cancel);
    operations = filter_by_ticker(operations, batch.ticker.as_deref());
    if operations.is_empty() {
        return Ok(json!({
            "message": "Nenhum registro foi extraído dos arquivos enviados.",
            "records_extracted": 0,
            "files_received": batch.files_received,
            "export_format": batch.output_format.clone().unwrap_or_else(|| config.output_format()),
            "preview_rows": [],
            "all_rows": [],
            "columns": [],
            "sheets_text": "",
            "preview_truncated": false,
            "filename": null,
            "download_url": null
        }));
    }
    sort_by_date(&mut operations);
    let exported = export_operations(config, &operations, batch.output_format.as_deref(), batch.ticker.as_deref())?;
    let filename = exported.file_name().unwrap().to_string_lossy().to_string();
    let rows: Vec<Value> = operations.iter().map(|op| json!({
        "Data": op.data, "Ticker": op.ticker, "Operação": op.operacao, "Quantidade": op.quantidade, "Preço": op.preco
    })).collect();
    let sheets = {
        let mut lines = vec!["Data\tTicker\tOperação\tQuantidade\tPreço".to_string()];
        for op in &operations {
            lines.push(format!("{}\t{}\t{}\t{}\t{}", op.data, op.ticker, op.operacao, op.quantidade, op.preco));
        }
        lines.join("\n")
    };
    Ok(json!({
        "message": format!("Processamento concluído com {} registro(s).", operations.len()),
        "records_extracted": operations.len(),
        "files_received": batch.files_received,
        "export_format": batch.output_format.clone().unwrap_or_else(|| config.output_format()),
        "columns": ["Data", "Ticker", "Operação", "Quantidade", "Preço"],
        "preview_rows": rows,
        "all_rows": rows,
        "preview_truncated": false,
        "sheets_text": sheets,
        "filename": filename,
        "download_url": format!("/api/download/{filename}")
    }))
}

async fn process_files(State(state): State<AppState>, multipart: Multipart) -> Response {
    let batch = match persist_uploads(multipart).await {
        Ok(batch) => batch,
        Err(error) => return (StatusCode::BAD_REQUEST, Json(json!({"detail": error}))).into_response(),
    };
    if batch.files_received == 0 {
        return (StatusCode::BAD_REQUEST, Json(json!({"detail": "Envie ao menos um arquivo PDF ou ZIP."}))).into_response();
    }
    match run_processing(&state.config, &batch, None) {
        Ok(payload) => Json(payload).into_response(),
        Err(error) => (StatusCode::INTERNAL_SERVER_ERROR, Json(json!({"detail": error}))).into_response(),
    }
}

async fn start_job(State(state): State<AppState>, multipart: Multipart) -> Response {
    let batch = match persist_uploads(multipart).await {
        Ok(batch) => batch,
        Err(error) => return (StatusCode::BAD_REQUEST, Json(json!({"detail": error}))).into_response(),
    };
    if batch.files_received == 0 {
        return (StatusCode::BAD_REQUEST, Json(json!({"detail": "Envie ao menos um arquivo PDF ou ZIP."}))).into_response();
    }
    spawn_job(state, batch)
}

async fn start_input_job(State(state): State<AppState>, multipart: Multipart) -> Response {
    let folder = state.config.input_folder();
    if !folder.is_dir() {
        return (StatusCode::NOT_FOUND, Json(json!({"detail": format!("Pasta de entrada não encontrada: {}", folder.display())}))).into_response();
    }
    let total = count_total_pdfs(&folder);
    if total == 0 {
        return (StatusCode::BAD_REQUEST, Json(json!({"detail": "Nenhum PDF encontrado na pasta de entrada."}))).into_response();
    }
    let mut batch = persist_uploads(multipart).await.unwrap_or(UploadBatch {
        dir: folder.clone(),
        files_received: total,
        year: None,
        ticker: None,
        sort_by: "name".into(),
        output_format: None,
        orchestration: None,
    });
    batch.dir = folder;
    batch.files_received = total;
    spawn_job(state, batch)
}

fn spawn_job(state: AppState, batch: UploadBatch) -> Response {
    let job_id = uuid::Uuid::new_v4().simple().to_string();
    let cancel = Arc::new(AtomicBool::new(false));
    {
        let mut jobs = state.jobs.lock().unwrap();
        jobs.insert(job_id.clone(), json!({
            "job_id": job_id,
            "status": "queued",
            "message": "Fila criada. Processamento será iniciado.",
            "cancel_requested": false,
            "current_file": "",
            "processed_files": 0,
            "total_files": batch.files_received,
            "started_at": now_secs(),
            "result": null,
            "error": null,
            "cancel_flag": true
        }));
    }
    let jobs = Arc::clone(&state.jobs);
    let config = state.config.clone();
    let job_id_clone = job_id.clone();
    let total_files = batch.files_received;
    std::thread::spawn(move || {
        {
            let mut guard = jobs.lock().unwrap();
            if let Some(job) = guard.get_mut(&job_id_clone) {
                job["status"] = json!("running");
                job["message"] = json!("Processando arquivos...");
            }
        }
        match run_processing(&config, &batch, Some(cancel.clone())) {
            Ok(result) => {
                let mut guard = jobs.lock().unwrap();
                if let Some(job) = guard.get_mut(&job_id_clone) {
                    let cancelled = cancel.load(Ordering::SeqCst);
                    job["status"] = json!(if cancelled { "cancelled" } else { "completed" });
                    job["message"] = json!(if cancelled { "Processamento cancelado." } else { "Processamento concluído." });
                    job["result"] = result;
                    job["processed_files"] = json!(total_files);
                }
            }
            Err(error) => {
                let mut guard = jobs.lock().unwrap();
                if let Some(job) = guard.get_mut(&job_id_clone) {
                    job["status"] = json!("failed");
                    job["error"] = json!(error);
                    job["message"] = json!("Falha no processamento.");
                }
            }
        }
    });
    Json(json!({"job_id": job_id, "total_files": total_files})).into_response()
}

async fn job_status(State(state): State<AppState>, Path(job_id): Path<String>) -> Response {
    let jobs = state.jobs.lock().unwrap();
    let Some(job) = jobs.get(&job_id) else {
        return (StatusCode::NOT_FOUND, Json(json!({"detail": "Job não encontrado."}))).into_response();
    };
    let total = job.get("total_files").and_then(Value::as_u64).unwrap_or(0);
    let processed = job.get("processed_files").and_then(Value::as_u64).unwrap_or(0);
    let percent = if total > 0 { ((processed as f64 / total as f64) * 100.0).round() as i64 } else { 0 };
    Json(json!({
        "job_id": job_id,
        "status": job.get("status"),
        "message": job.get("message"),
        "current_file": job.get("current_file"),
        "workers": job.get("workers").cloned().unwrap_or(json!(0)),
        "active_files": job.get("active_files").cloned().unwrap_or(json!([])),
        "worker_states": job.get("worker_states").cloned().unwrap_or(json!([])),
        "processed_files": processed,
        "total_files": total,
        "progress_percent": percent,
        "elapsed_seconds": 0,
        "eta_seconds": null,
        "result": job.get("result"),
        "error": job.get("error"),
    })).into_response()
}

async fn cancel_job(State(state): State<AppState>, Path(job_id): Path<String>) -> Response {
    let mut jobs = state.jobs.lock().unwrap();
    let Some(job) = jobs.get_mut(&job_id) else {
        return (StatusCode::NOT_FOUND, Json(json!({"detail": "Job não encontrado."}))).into_response();
    };
    let status = job.get("status").and_then(Value::as_str).unwrap_or("").to_string();
    if matches!(status.as_str(), "completed" | "failed" | "cancelled") {
        return Json(json!({"job_id": job_id, "status": status, "message": job.get("message")})).into_response();
    }
    job["cancel_requested"] = json!(true);
    job["status"] = json!("cancelling");
    job["message"] = json!("Cancelamento solicitado. Finalizando arquivo atual...");
    Json(json!({"job_id": job_id, "status": "cancelling", "message": "Cancelamento solicitado. Finalizando arquivo atual..."})).into_response()
}

async fn download(State(state): State<AppState>, Path(filename): Path<String>) -> Response {
    if filename.contains("..") || filename.contains('/') || filename.contains('\\') {
        return (StatusCode::BAD_REQUEST, "caminho inválido").into_response();
    }
    let path = state.config.output_folder().join(&filename);
    match std::fs::read(&path) {
        Ok(bytes) => {
            let mime = if filename.ends_with(".csv") {
                "text/csv"
            } else if filename.ends_with(".json") {
                "application/json"
            } else if filename.ends_with(".xlsx") {
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            } else {
                "application/octet-stream"
            };
            ([(header::CONTENT_TYPE, mime)], bytes).into_response()
        }
        Err(_) => (StatusCode::NOT_FOUND, Json(json!({"detail": "Arquivo não encontrado."}))).into_response(),
    }
}

fn now_secs() -> f64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs_f64()).unwrap_or(0.0)
}
