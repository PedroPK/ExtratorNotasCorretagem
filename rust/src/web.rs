//! API HTTP da web de notas, OCR de dividendos e processamentos.

use crate::config::Config;
use crate::dedup::sort_by_date;
use crate::dividends::{sheets_payload, DividendRow};
use crate::export::export_operations;
use crate::flags::{orchestration_enabled, parse_flag};
use crate::jobs::{JobKind, JobManager, JobStatus, Outcome, Progress, StartError, SystemAction};
use crate::listing::count_total_pdfs;
use crate::model::Operation;
use crate::ocr::process_image_bytes;
use crate::pages::notes_page;
use crate::pipeline::{filter_by_ticker, panic_text, process_path, FileReader, ReadControl};
use crate::readers::{ReaderPool, STUCK_MESSAGE};
use axum::extract::multipart::MultipartError;
use axum::extract::{DefaultBodyLimit, Multipart, Path, State};
use axum::http::{header, StatusCode};
use axum::response::{Html, IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use serde_json::{json, Value};
use std::any::Any;
use std::net::SocketAddr;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::path::PathBuf;
use std::sync::Arc;
use std::time::{Duration, Instant};
use tokio::net::TcpListener;
use tokio::sync::oneshot;

/// Modo demonstração: estes arquivos ficam em andamento até a parada ou o prazo.
const DEMO_SAMPLE_FILE: &str = "e2e_sample.pdf";
const DEMO_HOLD_FILE: &str = "e2e_interrupt.pdf";
const DEMO_HOLD_IMAGE_STEM: &str = "e2e_interrupt";
const DEMO_HOLD: Duration = Duration::from_secs(10);
const DEMO_STEP: Duration = Duration::from_millis(900);

/// Marca a instância criada por um reinício, que espera a porta liberar.
const RESTARTED_ENV: &str = "EXTRATOR_WEB_RESTARTED";
/// Tempo para a resposta chegar ao navegador antes de o processo sair.
const RESPONSE_GRACE: Duration = Duration::from_millis(600);

const INVALID_IMAGE: &str = "Imagem inválida";
/// Total de um envio (todos os arquivos juntos).
const MAX_UPLOAD_BYTES: usize = 50 * 1024 * 1024;
const UPLOAD_TOO_LARGE: &str = "Envio grande demais: o limite é de 50 MB por vez.";

#[derive(Clone)]
pub struct WebOptions {
    pub host: String,
    pub port: u16,
    pub allow_shutdown: bool,
    pub open_browser: bool,
}

/// Leitura de imagem (contrato C3).
pub type ImageReader = Arc<dyn Fn(&[u8], Option<&str>) -> Result<Value, String> + Send + Sync>;
/// Encerra ou reinicia a aplicação. Só retorna `Err` quando não foi possível.
pub type SystemRunner = Arc<dyn Fn(SystemAction) -> Result<(), String> + Send + Sync>;

/// O que o servidor usa. Os testes substituem as leituras e a ação do sistema.
#[derive(Clone)]
pub struct WebDeps {
    pub config: Config,
    pub allow_shutdown: bool,
    pub demo: bool,
    pub jobs: Arc<JobManager>,
    pub file_reader: Option<FileReader>,
    pub image_reader: ImageReader,
    pub system_runner: SystemRunner,
    /// Processos leitores, para a parada encerrar a leitura no meio. Sem eles
    /// (testes com leitura simulada), lê neste processo.
    pub readers: Option<Arc<ReaderPool>>,
}

impl WebDeps {
    pub fn new(config: Config, allow_shutdown: bool) -> Self {
        Self {
            config,
            allow_shutdown,
            demo: std::env::var("WEBAPP_E2E_DEMO").ok().as_deref() == Some("1"),
            jobs: Arc::new(JobManager::new()),
            file_reader: None,
            image_reader: Arc::new(process_image_bytes),
            system_runner: process_runner(),
            readers: None,
        }
    }
}

#[derive(Clone)]
struct AppState {
    deps: WebDeps,
    boot_id: String,
}

pub fn router(allow_shutdown: bool) -> Router {
    router_with(WebDeps::new(Config::load(), allow_shutdown))
}

pub fn router_with(deps: WebDeps) -> Router {
    let _ = std::fs::create_dir_all(deps.config.output_folder());
    let state = AppState {
        deps,
        boot_id: uuid::Uuid::new_v4().simple().to_string(),
    };
    Router::new()
        .route("/", get(index))
        .route("/api/process-image", post(process_image))
        .route("/api/process-image/start", post(start_image_job))
        .route("/api/process", post(process_files))
        .route("/api/process/start", post(start_job))
        .route("/api/process/input", get(input_status))
        .route("/api/process/input/start", post(start_input_job))
        .route("/api/process/current", get(current_job))
        .route("/api/process/status/{job_id}", get(job_status))
        .route("/api/process/cancel/{job_id}", post(cancel_job))
        .route("/api/system/health", get(health))
        .route("/api/system/shutdown", post(shutdown))
        .route("/api/system/reboot", post(reboot))
        .route("/api/download/{filename}", get(download))
        .layer(DefaultBodyLimit::max(MAX_UPLOAD_BYTES))
        .with_state(state)
}

pub async fn serve_webapp(options: WebOptions) {
    let mut deps = WebDeps::new(Config::load(), options.allow_shutdown);
    match ReaderPool::for_current_exe() {
        Ok(readers) => deps.readers = Some(Arc::new(readers)),
        Err(error) => eprintln!("Sem processo leitor, a parada espera a leitura: {error}"),
    }
    let app = router_with(deps);
    let addr: SocketAddr = format!("{}:{}", options.host, options.port)
        .parse()
        .unwrap_or_else(|_| SocketAddr::from(([0, 0, 0, 0], options.port)));
    if options.open_browser {
        let host = if options.host == "0.0.0.0" {
            "127.0.0.1"
        } else {
            &options.host
        };
        let url = format!("http://{host}:{}", options.port);
        std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_secs(1));
            let _ = webbrowser_open(&url);
        });
    }
    let listener = bind(addr).await.expect("bind webapp");
    axum::serve(listener, app).await.expect("serve webapp");
}

/// Depois de um reinício, a porta pode demorar a ficar livre.
async fn bind(addr: SocketAddr) -> std::io::Result<TcpListener> {
    let restarted = std::env::var_os(RESTARTED_ENV).is_some();
    let deadline = Instant::now() + Duration::from_secs(10);
    loop {
        match TcpListener::bind(addr).await {
            Err(_) if restarted && Instant::now() < deadline => {
                tokio::time::sleep(Duration::from_millis(250)).await;
            }
            result => return result,
        }
    }
}

fn webbrowser_open(url: &str) -> std::io::Result<()> {
    #[cfg(windows)]
    {
        std::process::Command::new("cmd")
            .args(["/C", "start", "", url])
            .spawn()?;
    }
    #[cfg(not(windows))]
    {
        std::process::Command::new("xdg-open").arg(url).spawn()?;
    }
    Ok(())
}

/// Ação real sobre este processo.
fn process_runner() -> SystemRunner {
    // Guardado na subida: se o executável for trocado no disco, o caminho continua o mesmo.
    let executable = std::env::current_exe();
    Arc::new(move |action| {
        std::thread::sleep(RESPONSE_GRACE);
        if action == SystemAction::Shutdown {
            std::process::exit(0);
        }
        let executable = executable
            .as_ref()
            .map_err(|error| format!("Executável não encontrado: {error}"))?;
        println!("Reiniciando a aplicação...");
        restart(executable)
    })
}

/// Mesmo executável e argumentos, sem abrir outra aba do navegador.
fn restart_command(executable: &std::path::Path) -> std::process::Command {
    let mut command = std::process::Command::new(executable);
    command
        .args(
            std::env::args_os()
                .skip(1)
                .filter(|arg| arg != "--open-browser" && arg != "--no-open-browser"),
        )
        .arg("--no-open-browser")
        .env(RESTARTED_ENV, "1");
    command
}

#[cfg(unix)]
fn restart(executable: &std::path::Path) -> Result<(), String> {
    use std::os::unix::process::CommandExt;
    // `exec` só retorna quando falha.
    let error = restart_command(executable).exec();
    Err(format!("Não foi possível reiniciar: {error}"))
}

#[cfg(windows)]
fn restart(executable: &std::path::Path) -> Result<(), String> {
    use std::os::windows::process::CommandExt;
    const CREATE_NEW_CONSOLE: u32 = 0x0000_0010;
    const CREATE_NEW_PROCESS_GROUP: u32 = 0x0000_0200;
    restart_command(executable)
        .creation_flags(CREATE_NEW_CONSOLE | CREATE_NEW_PROCESS_GROUP)
        .spawn()
        .map_err(|error| format!("Não foi possível reiniciar: {error}"))?;
    std::process::exit(0);
}

async fn index(State(state): State<AppState>) -> Html<String> {
    Html(notes_page(&state.deps.config))
}

async fn health(State(state): State<AppState>) -> Json<Value> {
    Json(json!({
        "status": "ok",
        "boot_id": state.boot_id,
        "orchestration_enabled": orchestration_enabled(&state.deps.config, None),
    }))
}

fn refusal(status: StatusCode, detail: impl Into<String>) -> Response {
    (status, Json(json!({"detail": detail.into()}))).into_response()
}

fn busy(error: StartError) -> Response {
    let mut content = json!({"detail": error.detail()});
    if let Some(job_id) = error.job_id() {
        content["job_id"] = json!(job_id);
    }
    (StatusCode::CONFLICT, Json(content)).into_response()
}

async fn shutdown(State(state): State<AppState>) -> Response {
    if !state.deps.allow_shutdown {
        return refusal(
            StatusCode::FORBIDDEN,
            "Encerramento remoto não está habilitado.",
        );
    }
    match request_system_action(&state, SystemAction::Shutdown) {
        Ok(job_id) => Json(json!({
            "status": "shutting_down",
            "message": "Servidor será encerrado em instantes.",
            "interrupting_job": job_id,
        }))
        .into_response(),
        Err(response) => *response,
    }
}

async fn reboot(State(state): State<AppState>) -> Response {
    if !state.deps.allow_shutdown {
        return refusal(
            StatusCode::FORBIDDEN,
            "Reinício remoto não está habilitado.",
        );
    }
    match request_system_action(&state, SystemAction::Reboot) {
        Ok(job_id) => Json(json!({
            "status": "rebooting",
            "boot_id": state.boot_id,
            "message": "Uma nova instância será carregada em instantes.",
            "interrupting_job": job_id,
        }))
        .into_response(),
        Err(response) => *response,
    }
}

/// Bloqueia inícios, pede a parada e devolve o job que será interrompido.
/// A ação acontece depois, sem job ativo.
fn request_system_action(
    state: &AppState,
    action: SystemAction,
) -> Result<Option<String>, Box<Response>> {
    let jobs = &state.deps.jobs;
    let blocked = jobs
        .block_starts(action)
        .map_err(|pending| Box::new(refusal(StatusCode::CONFLICT, pending.detail())))?;
    let job_id = blocked.interrupting_job;
    if !blocked.created {
        return Ok(job_id);
    }
    if let Some(job_id) = &job_id {
        // Recusado quando a planilha já está sendo gravada: a espera cobre esse caso.
        let _ = jobs.request_stop(job_id);
    }
    let waiting = (
        Arc::clone(jobs),
        Arc::clone(&state.deps.system_runner),
        state.deps.readers.clone(),
        job_id.clone(),
    );
    let spawned = std::thread::Builder::new()
        .name("system-action".into())
        .spawn(move || {
            let (jobs, runner, readers, job_id) = waiting;
            run_system_action(&jobs, &runner, readers, action, job_id.as_deref());
        });
    if let Err(error) = spawned {
        jobs.unblock_starts(Some(error.to_string()));
        return Err(Box::new(refusal(
            StatusCode::INTERNAL_SERVER_ERROR,
            format!("Não foi possível registrar o pedido: {error}"),
        )));
    }
    Ok(job_id)
}

fn run_system_action(
    jobs: &JobManager,
    runner: &SystemRunner,
    readers: Option<Arc<ReaderPool>>,
    action: SystemAction,
    job_id: Option<&str>,
) {
    jobs.wait_idle();
    let job = job_id.and_then(|id| jobs.get(id));
    let failure = match job {
        Some(job) if job.status == JobStatus::Failed => Some(job.error.unwrap_or(job.message)),
        _ => {
            // `exit` e `exec` não passam pelo `Drop` dos leitores.
            if let Some(readers) = readers {
                readers.close_all();
            }
            catch_unwind(AssertUnwindSafe(|| runner(action)))
                .unwrap_or_else(|panic| Err(panic_reason(panic)))
                .err()
        }
    };
    if let Some(reason) = failure {
        eprintln!("Ação {} cancelada: {reason}", action.as_str());
        jobs.unblock_starts(Some(reason));
    }
}

async fn input_status(State(state): State<AppState>) -> Json<Value> {
    let folder = state.deps.config.input_folder();
    let exists = folder.is_dir();
    let total = if exists { count_total_pdfs(&folder) } else { 0 };
    Json(json!({"folder": folder.to_string_lossy(), "exists": exists, "total_files": total}))
}

/// Pasta temporária de um envio, apagada em todos os caminhos.
struct TempUpload(PathBuf);

impl TempUpload {
    fn create() -> std::io::Result<Self> {
        let dir =
            std::env::temp_dir().join(format!("extrator_web_{}", uuid::Uuid::new_v4().simple()));
        std::fs::create_dir_all(&dir)?;
        Ok(Self(dir))
    }
}

impl Drop for TempUpload {
    fn drop(&mut self) {
        discard_folder(&self.0);
    }
}

/// Apaga uma pasta criada por um processamento; devolve o caminho se ele sobrar.
fn discard_folder(folder: &std::path::Path) -> Option<String> {
    match std::fs::remove_dir_all(folder) {
        Err(error) if error.kind() != std::io::ErrorKind::NotFound => {
            eprintln!("Não foi possível apagar {}: {error}", folder.display());
        }
        _ => {}
    }
    folder.exists().then(|| folder.display().to_string())
}

/// Só o último componente do nome recebido; vazio ou pasta é recusado.
fn upload_name(filename: &str) -> Option<&str> {
    let name = filename.rsplit(['/', '\\']).next()?;
    // No Windows, "C:nota.pdf" aponta para outra unidade.
    #[cfg(windows)]
    let name = name.rsplit(':').next()?;
    (!matches!(name, "" | "." | "..")).then_some(name)
}

struct NotesForm {
    files: Vec<String>,
    year: Option<i32>,
    ticker: Option<String>,
    sort_by: String,
    output_format: Option<String>,
    orchestration: Option<String>,
}

/// Motivo de uma falha ao receber o formulário; o tamanho é dito com todas as letras.
fn upload_error(error: MultipartError) -> String {
    if error.status() == StatusCode::PAYLOAD_TOO_LARGE {
        UPLOAD_TOO_LARGE.into()
    } else {
        error.to_string()
    }
}

/// Lê o formulário; os arquivos só são gravados quando há pasta de destino.
async fn read_form(
    mut multipart: Multipart,
    destination: Option<&std::path::Path>,
) -> Result<NotesForm, String> {
    let mut form = NotesForm {
        files: Vec::new(),
        year: None,
        ticker: None,
        sort_by: "name".into(),
        output_format: None,
        orchestration: None,
    };
    while let Some(field) = multipart.next_field().await.map_err(upload_error)? {
        let name = field.name().unwrap_or("").to_string();
        match name.as_str() {
            "files" | "file" => {
                let Some(destination) = destination else {
                    continue;
                };
                let Some(filename) = field.file_name().and_then(upload_name) else {
                    continue;
                };
                let filename = filename.to_string();
                let lower = filename.to_ascii_lowercase();
                if lower.ends_with(".pdf") || lower.ends_with(".zip") {
                    let bytes = field.bytes().await.map_err(upload_error)?;
                    std::fs::write(destination.join(&filename), bytes)
                        .map_err(|e| e.to_string())?;
                    form.files.push(filename);
                }
            }
            "year" => form.year = field.text().await.ok().and_then(|v| v.parse().ok()),
            "ticker" => form.ticker = field.text().await.ok().filter(|v| !v.is_empty()),
            "sort_by" => form.sort_by = field.text().await.unwrap_or_else(|_| "name".into()),
            "output_format" => form.output_format = field.text().await.ok(),
            "orchestration" => form.orchestration = field.text().await.ok(),
            _ => {}
        }
    }
    Ok(form)
}

async fn receive_notes(multipart: Multipart) -> Result<(TempUpload, NotesForm), Box<Response>> {
    let upload = TempUpload::create().map_err(|error| {
        Box::new(refusal(
            StatusCode::INTERNAL_SERVER_ERROR,
            error.to_string(),
        ))
    })?;
    let form = read_form(multipart, Some(&upload.0))
        .await
        .map_err(|error| Box::new(refusal(StatusCode::BAD_REQUEST, error)))?;
    if form.files.is_empty() {
        return Err(Box::new(refusal(
            StatusCode::BAD_REQUEST,
            "Envie ao menos um arquivo PDF ou ZIP.",
        )));
    }
    Ok((upload, form))
}

/// Uma leitura de notas pronta para rodar.
struct NotesRun {
    source: PathBuf,
    /// Pasta temporária do envio; a pasta de entrada nunca vem aqui.
    upload: Option<TempUpload>,
    form: NotesForm,
    total_files: usize,
    demo: bool,
    demo_hold: bool,
}

impl NotesRun {
    fn from_upload(deps: &WebDeps, upload: TempUpload, form: NotesForm) -> Self {
        let demo = deps.demo
            && form.files.iter().any(|name| {
                let name = name.to_lowercase();
                name == DEMO_SAMPLE_FILE || name == DEMO_HOLD_FILE
            });
        Self {
            source: upload.0.clone(),
            upload: Some(upload),
            total_files: form.files.len(),
            demo,
            demo_hold: false,
            form,
        }
    }
}

/// Roda o processamento fora do laço do servidor: ele termina mesmo que o
/// navegador desconecte. O canal avisa o fim.
fn start_worker(
    deps: &WebDeps,
    job_id: &str,
    work: impl FnOnce() + Send + 'static,
) -> Result<oneshot::Receiver<()>, Box<Response>> {
    let (done, finished) = oneshot::channel();
    let spawned = std::thread::Builder::new()
        .name("job".into())
        .spawn(move || {
            work();
            let _ = done.send(());
        });
    match spawned {
        Ok(_) => Ok(finished),
        Err(error) => {
            deps.jobs.finish(
                job_id,
                Outcome::Failed {
                    error: error.to_string(),
                    message: "Falha ao iniciar a leitura.".into(),
                },
            );
            Err(Box::new(refusal(
                StatusCode::INTERNAL_SERVER_ERROR,
                error.to_string(),
            )))
        }
    }
}

fn panic_reason(panic: Box<dyn Any + Send>) -> String {
    format!("Falha inesperada: {}", panic_text(panic.as_ref()))
}

/// Leva o job a um status final em todos os caminhos. `read` devolve `None`
/// quando a leitura foi interrompida.
fn execute_job(
    deps: &WebDeps,
    job_id: &str,
    upload: Option<TempUpload>,
    read: impl FnOnce() -> Result<Option<Value>, String>,
) {
    let jobs = &deps.jobs;
    let outcome = catch_unwind(AssertUnwindSafe(|| {
        // Um job interrompido ainda na fila não inicia a leitura.
        if jobs.mark_running(job_id, "Iniciando processamento...") {
            read()
        } else {
            Ok(None)
        }
    }))
    .unwrap_or_else(|panic| Err(panic_reason(panic)));

    match outcome {
        Ok(Some(result)) if jobs.begin_commit(job_id) => {
            drop(upload);
            let total = jobs.get(job_id).map(|job| job.total_files);
            jobs.update_progress(
                job_id,
                Progress {
                    processed_files: total,
                    ..Progress::default()
                },
            );
            let message = result["message"]
                .as_str()
                .unwrap_or("Processamento concluído.")
                .to_string();
            jobs.finish(job_id, Outcome::Completed { result, message });
        }
        // Passar pelo ponto sem volta aqui decide, sob o lock, entre falha e parada.
        Err(error) if jobs.begin_commit(job_id) => {
            eprintln!("Falha no processamento {job_id}: {error}");
            drop(upload);
            jobs.finish(
                job_id,
                Outcome::Failed {
                    error,
                    message: "Falha durante o processamento.".into(),
                },
            );
        }
        other => {
            if let Err(error) = other {
                eprintln!("Erro depois do pedido de interrupção ({job_id}): {error}");
            }
            finish_interrupted(deps, job_id, upload);
        }
    }

    // Nenhum job fica ativo depois que quem o executava saiu.
    let reason = "O processamento terminou sem status final.";
    if !jobs.fail_stop(job_id, reason) {
        // Sem efeito quando o job já está num status final.
        jobs.finish(
            job_id,
            Outcome::Failed {
                error: reason.into(),
                message: "Falha durante o processamento.".into(),
            },
        );
    }
}

/// Apaga o que o job criou e só então o marca como interrompido.
fn finish_interrupted(deps: &WebDeps, job_id: &str, upload: Option<TempUpload>) {
    let cleaned = catch_unwind(AssertUnwindSafe(|| {
        let mut folders = vec![deps.config.jobs_folder().join(job_id)];
        folders.extend(upload.as_ref().map(|upload| upload.0.clone()));
        folders
            .iter()
            .filter_map(|folder| discard_folder(folder))
            .collect::<Vec<_>>()
    }));
    // "Interrompido" só aparece quando nenhuma leitura continua rodando.
    if deps.readers.as_ref().is_some_and(|readers| readers.stuck()) {
        deps.jobs.fail_stop(job_id, STUCK_MESSAGE);
        return;
    }
    match cleaned {
        Ok(leftovers) => {
            let message = (!leftovers.is_empty()).then(|| {
                format!(
                    "Interrompido. Não foi possível apagar: {}",
                    leftovers.join(", ")
                )
            });
            eprintln!(
                "Processamento {job_id} interrompido. {}",
                message.as_deref().unwrap_or("")
            );
            deps.jobs.finish(job_id, Outcome::Cancelled { message });
        }
        Err(panic) => {
            deps.jobs.fail_stop(job_id, &panic_reason(panic));
        }
    }
}

fn run_notes_job(deps: &WebDeps, job_id: &str, mut run: NotesRun) {
    let upload = run.upload.take();
    execute_job(deps, job_id, upload, || read_notes(deps, job_id, &run));
}

/// Lê, filtra e exporta. Devolve `None` quando o processamento foi interrompido.
fn read_notes(deps: &WebDeps, job_id: &str, run: &NotesRun) -> Result<Option<Value>, String> {
    let config = &deps.config;
    let operations = if run.demo {
        read_demo_notes(deps, job_id, run)
    } else {
        let parallel = orchestration_enabled(config, parse_flag(run.form.orchestration.as_deref()));
        let jobs = Arc::clone(&deps.jobs);
        let progress = {
            let (jobs, job_id) = (Arc::clone(&jobs), job_id.to_string());
            Arc::new(move |update: Value| jobs.update_progress(&job_id, progress_from(&update)))
        };
        let stop_requested: Arc<dyn Fn() -> bool + Send + Sync> = {
            let (jobs, job_id) = (Arc::clone(&jobs), job_id.to_string());
            Arc::new(move || jobs.stop_requested(&job_id))
        };
        let reader = deps.file_reader.clone().or_else(|| {
            let readers = deps.readers.as_ref()?;
            Some(readers.file_reader(Arc::clone(&stop_requested)))
        });
        let control = ReadControl {
            job_id: job_id.to_string(),
            stop_requested,
            begin_commit: {
                let job_id = job_id.to_string();
                Arc::new(move || jobs.begin_commit(&job_id))
            },
            reader,
        };
        process_path(
            config,
            &run.source,
            run.form.year,
            &run.form.sort_by,
            parallel,
            Some(progress),
            Some(control),
        )
    };

    // Ponto sem volta: daqui em diante há filtro, planilha e conclusão.
    if !deps.jobs.begin_commit(job_id) {
        return Ok(None);
    }
    export_notes(config, operations, run).map(Some)
}

fn export_notes(
    config: &Config,
    operations: Vec<Operation>,
    run: &NotesRun,
) -> Result<Value, String> {
    let form = &run.form;
    let mut operations = filter_by_ticker(operations, form.ticker.as_deref());
    let export_format = form
        .output_format
        .clone()
        .unwrap_or_else(|| config.output_format());
    if operations.is_empty() {
        return Ok(json!({
            "message": "Nenhum registro foi extraído dos arquivos enviados.",
            "records_extracted": 0,
            "files_received": run.total_files,
            "export_format": export_format,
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
    let exported = export_operations(
        config,
        &operations,
        form.output_format.as_deref(),
        form.ticker.as_deref(),
    )?;
    let filename = exported
        .file_name()
        .ok_or("Planilha sem nome de arquivo.")?
        .to_string_lossy()
        .to_string();
    let rows: Vec<Value> = operations
        .iter()
        .map(|op| {
            json!({
                "Data": op.data,
                "Ticker": op.ticker,
                "Operação": op.operacao,
                "Quantidade": op.quantidade,
                "Preço": op.preco
            })
        })
        .collect();
    let mut lines = vec!["Data\tTicker\tOperação\tQuantidade\tPreço".to_string()];
    for op in &operations {
        lines.push(format!(
            "{}\t{}\t{}\t{}\t{}",
            op.data, op.ticker, op.operacao, op.quantidade, op.preco
        ));
    }
    Ok(json!({
        "message": format!("Processamento concluído com {} registro(s).", operations.len()),
        "records_extracted": operations.len(),
        "files_received": run.total_files,
        "export_format": export_format,
        "columns": ["Data", "Ticker", "Operação", "Quantidade", "Preço"],
        "preview_rows": rows,
        "all_rows": rows,
        "preview_truncated": false,
        "sheets_text": lines.join("\n"),
        "filename": filename,
        "download_url": format!("/api/download/{filename}")
    }))
}

/// Segura o processamento de demonstração até o pedido de parada ou o prazo.
fn hold_demo(jobs: &JobManager, job_id: &str) {
    let deadline = Instant::now() + DEMO_HOLD;
    while !jobs.stop_requested(job_id) && Instant::now() < deadline {
        std::thread::sleep(Duration::from_millis(50));
    }
}

fn read_demo_notes(deps: &WebDeps, job_id: &str, run: &NotesRun) -> Vec<Operation> {
    let total = run.total_files as u64;
    let report = |stage: &str, current: &str, processed: u64| {
        deps.jobs.update_progress(
            job_id,
            progress_from(&json!({
                "stage": stage,
                "current_file": current,
                "processed_files": processed,
                "failed_files": 0,
                "total_files": total,
            })),
        );
    };
    report("started", DEMO_SAMPLE_FILE, 0);
    std::thread::sleep(DEMO_STEP);
    report("processing", DEMO_SAMPLE_FILE, 0);
    if run.demo_hold {
        hold_demo(&deps.jobs, job_id);
    }
    std::thread::sleep(DEMO_STEP);
    report("processed", DEMO_SAMPLE_FILE, total);
    report("finished", "", total);
    [
        ("10/05/2026", "VALE3", "C", "10", "58.42"),
        ("11/05/2026", "PETR4", "V", "5", "37.10"),
        ("12/05/2026", "PSSA3", "C", "30", "28.33"),
        ("13/05/2026", "ITSA4", "C", "12", "11.90"),
    ]
    .into_iter()
    .map(|(data, ticker, operacao, quantidade, preco)| Operation {
        data: data.into(),
        ticker: ticker.into(),
        operacao: operacao.into(),
        quantidade: quantidade.into(),
        preco: preco.into(),
        origem: String::new(),
        arquivo: DEMO_SAMPLE_FILE.into(),
        pagina: None,
    })
    .collect()
}

fn demo_image_payload() -> Value {
    let rows: Vec<DividendRow> = [
        ("10/05/2026", "VALE3", "10", "58,42"),
        ("10/05/2026", "ITSA4", "12", "11,90"),
        ("11/05/2026", "PSSA3", "30", "28,33"),
    ]
    .into_iter()
    .map(|(data, ticker, quantidade, valor)| DividendRow {
        data: data.into(),
        ticker: ticker.into(),
        tipo: "D".into(),
        quantidade: quantidade.into(),
        valor: valor.into(),
    })
    .collect();
    sheets_payload(&rows)
}

fn progress_from(update: &Value) -> Progress {
    let text = |field: &str| update.get(field).and_then(Value::as_str);
    let number = |field: &str| update.get(field).and_then(Value::as_u64);
    let list = |field: &str| update.get(field).and_then(Value::as_array);
    let file = text("current_file").unwrap_or("");
    let message = match text("stage") {
        Some("processing") if !file.is_empty() => format!("Processando arquivo: {file}"),
        Some("processed") => format!("Arquivo concluído: {file}"),
        Some("error") => format!("Arquivo com erro: {file}"),
        _ => "Processando arquivos...".into(),
    };
    Progress {
        message: Some(message),
        current_file: text("current_file").map(str::to_string),
        total_files: number("total_files"),
        processed_files: number("processed_files"),
        failed_files: number("failed_files"),
        workers: number("workers"),
        active_files: list("active_files").map(|files| {
            files
                .iter()
                .filter_map(|file| file.as_str().map(str::to_string))
                .collect()
        }),
        worker_states: list("worker_states").cloned(),
    }
}

/// Resposta das rotas antigas, que respondem no fim do processamento.
async fn sync_response(deps: &WebDeps, job_id: &str, finished: oneshot::Receiver<()>) -> Response {
    let _ = finished.await;
    let Some(job) = deps.jobs.get(job_id) else {
        return refusal(StatusCode::INTERNAL_SERVER_ERROR, "Processamento perdido.");
    };
    match (job.status, job.result) {
        (JobStatus::Completed, Some(result)) => Json(result).into_response(),
        (JobStatus::Cancelled, _) => {
            Json(json!({"job_id": job_id, "status": "cancelled"})).into_response()
        }
        _ => {
            let detail = job.error.unwrap_or(job.message);
            let status = if detail.starts_with(INVALID_IMAGE) {
                StatusCode::BAD_REQUEST
            } else {
                StatusCode::INTERNAL_SERVER_ERROR
            };
            refusal(status, detail)
        }
    }
}

async fn process_files(State(state): State<AppState>, multipart: Multipart) -> Response {
    let deps = state.deps;
    let (upload, form) = match receive_notes(multipart).await {
        Ok(received) => received,
        Err(response) => return *response,
    };
    let job_id = match deps
        .jobs
        .start(JobKind::Notes, form.files.len() as u64, "Fila criada.")
    {
        Ok(job_id) => job_id,
        Err(error) => return busy(error),
    };
    let run = NotesRun::from_upload(&deps, upload, form);
    let work = {
        let (deps, job_id) = (deps.clone(), job_id.clone());
        move || run_notes_job(&deps, &job_id, run)
    };
    match start_worker(&deps, &job_id, work) {
        Ok(finished) => sync_response(&deps, &job_id, finished).await,
        Err(response) => *response,
    }
}

fn start_notes_job(deps: WebDeps, run: NotesRun, message: &str) -> Response {
    let total_files = run.total_files;
    let job_id = match deps.jobs.start(JobKind::Notes, total_files as u64, message) {
        Ok(job_id) => job_id,
        Err(error) => return busy(error),
    };
    let work = {
        let (deps, job_id) = (deps.clone(), job_id.clone());
        move || run_notes_job(&deps, &job_id, run)
    };
    match start_worker(&deps, &job_id, work) {
        Ok(_) => Json(json!({"job_id": job_id, "total_files": total_files})).into_response(),
        Err(response) => *response,
    }
}

async fn start_job(State(state): State<AppState>, multipart: Multipart) -> Response {
    let (upload, form) = match receive_notes(multipart).await {
        Ok(received) => received,
        Err(response) => return *response,
    };
    let mut run = NotesRun::from_upload(&state.deps, upload, form);
    run.demo_hold = run.demo
        && run
            .form
            .files
            .iter()
            .any(|name| name.to_lowercase() == DEMO_HOLD_FILE);
    start_notes_job(state.deps, run, "Fila criada. Processamento será iniciado.")
}

async fn start_input_job(State(state): State<AppState>, multipart: Multipart) -> Response {
    let folder = state.deps.config.input_folder();
    if !folder.is_dir() {
        return refusal(
            StatusCode::NOT_FOUND,
            format!("Pasta de entrada não encontrada: {}", folder.display()),
        );
    }
    let total = count_total_pdfs(&folder);
    if total == 0 {
        return refusal(
            StatusCode::BAD_REQUEST,
            "Nenhum PDF encontrado na pasta de entrada.",
        );
    }
    let form = match read_form(multipart, None).await {
        Ok(form) => form,
        Err(error) => return refusal(StatusCode::BAD_REQUEST, error),
    };
    let run = NotesRun {
        source: folder,
        upload: None,
        form,
        total_files: total,
        demo: false,
        demo_hold: false,
    };
    start_notes_job(
        state.deps,
        run,
        "Fila criada. A pasta de entrada será processada.",
    )
}

struct ImageRequest {
    bytes: Vec<u8>,
    payment_date: Option<String>,
    demo_hold: bool,
}

/// Valida o envio antes de criar o job: o que não é imagem é recusado.
async fn receive_image(deps: &WebDeps, mut multipart: Multipart) -> Result<ImageRequest, String> {
    let mut bytes = Vec::new();
    let mut content_type = String::new();
    let mut payment_date = None;
    let mut demo_hold = false;
    while let Some(field) = multipart.next_field().await.map_err(upload_error)? {
        let name = field.name().unwrap_or("").to_string();
        if name == "file" {
            content_type = field.content_type().unwrap_or("").to_ascii_lowercase();
            let stem = field
                .file_name()
                .and_then(upload_name)
                .and_then(|name| std::path::Path::new(name).file_stem())
                .map(|stem| stem.to_string_lossy().to_lowercase());
            demo_hold = deps.demo && stem.as_deref() == Some(DEMO_HOLD_IMAGE_STEM);
            bytes = field.bytes().await.map_err(upload_error)?.to_vec();
        } else if name == "payment_date" {
            payment_date = field.text().await.ok();
        }
    }
    // Alguns clientes omitem o content-type; a decodificação abaixo decide.
    if bytes.is_empty() || (!content_type.is_empty() && !content_type.starts_with("image/")) {
        return Err("Envie um arquivo de imagem.".into());
    }
    if !deps.demo {
        image::load_from_memory(&bytes).map_err(|e| format!("{INVALID_IMAGE}: {e}"))?;
    }
    Ok(ImageRequest {
        bytes,
        payment_date,
        demo_hold,
    })
}

/// Com a parada pedida, a leitura é encerrada.
fn run_image_job(deps: &WebDeps, job_id: &str, request: ImageRequest) {
    execute_job(deps, job_id, None, || {
        deps.jobs.update_progress(
            job_id,
            Progress {
                message: Some("Lendo imagem...".into()),
                ..Progress::default()
            },
        );
        if !deps.demo {
            let date = request.payment_date.as_deref();
            return match &deps.readers {
                // `None`: a parada foi pedida e a leitura, encerrada.
                Some(readers) => readers
                    .read_image(&request.bytes, date, &|| deps.jobs.stop_requested(job_id))
                    .transpose(),
                None => (deps.image_reader)(&request.bytes, date).map(Some),
            };
        }
        if request.demo_hold {
            hold_demo(&deps.jobs, job_id);
            std::thread::sleep(DEMO_STEP);
        }
        Ok(Some(demo_image_payload()))
    });
}

/// Cria o job de imagem e o coloca para rodar.
async fn launch_image(
    deps: &WebDeps,
    multipart: Multipart,
) -> Result<(String, oneshot::Receiver<()>), Box<Response>> {
    let request = receive_image(deps, multipart)
        .await
        .map_err(|error| Box::new(refusal(StatusCode::BAD_REQUEST, error)))?;
    let job_id = deps
        .jobs
        .start(JobKind::Image, 1, "Lendo imagem...")
        .map_err(|error| Box::new(busy(error)))?;
    let work = {
        let (deps, job_id) = (deps.clone(), job_id.clone());
        move || run_image_job(&deps, &job_id, request)
    };
    let finished = start_worker(deps, &job_id, work)?;
    Ok((job_id, finished))
}

async fn process_image(State(state): State<AppState>, multipart: Multipart) -> Response {
    match launch_image(&state.deps, multipart).await {
        Ok((job_id, finished)) => sync_response(&state.deps, &job_id, finished).await,
        Err(response) => *response,
    }
}

async fn start_image_job(State(state): State<AppState>, multipart: Multipart) -> Response {
    match launch_image(&state.deps, multipart).await {
        Ok((job_id, _)) => Json(json!({"job_id": job_id, "total_files": 1})).into_response(),
        Err(response) => *response,
    }
}

async fn current_job(State(state): State<AppState>) -> Json<Value> {
    let jobs = &state.deps.jobs;
    // A ação é lida antes: se ela já terminou o job, a página não perde o pedido.
    let app_action = jobs.app_action().map(SystemAction::as_str);
    let app_action_error = jobs.app_action_error();
    Json(json!({
        "job": jobs.current().map(|job| job.payload()),
        "app_action": app_action,
        "app_action_error": app_action_error,
    }))
}

fn job_not_found() -> Response {
    refusal(StatusCode::NOT_FOUND, "Job não encontrado.")
}

async fn job_status(State(state): State<AppState>, Path(job_id): Path<String>) -> Response {
    match state.deps.jobs.get(&job_id) {
        Some(job) => Json(job.payload()).into_response(),
        None => job_not_found(),
    }
}

async fn cancel_job(State(state): State<AppState>, Path(job_id): Path<String>) -> Response {
    let Ok(accepted) = state.deps.jobs.request_stop(&job_id) else {
        return job_not_found();
    };
    let Some(job) = state.deps.jobs.get(&job_id) else {
        return job_not_found();
    };
    Json(json!({
        "job_id": job_id,
        "status": job.status.as_str(),
        "accepted": accepted,
        "message": job.message,
    }))
    .into_response()
}

async fn download(State(state): State<AppState>, Path(filename): Path<String>) -> Response {
    if filename.contains("..") || filename.contains('/') || filename.contains('\\') {
        return (StatusCode::BAD_REQUEST, "caminho inválido").into_response();
    }
    let path = state.deps.config.output_folder().join(&filename);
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
        Err(_) => refusal(StatusCode::NOT_FOUND, "Arquivo não encontrado."),
    }
}

#[cfg(test)]
mod progress_tests {
    use super::*;

    #[test]
    fn job_progress_preserves_worker_state_and_counts() {
        let jobs = JobManager::new();
        let job_id = jobs.start(JobKind::Notes, 4, "Fila").unwrap();
        jobs.mark_running(&job_id, "Iniciando");
        let update = json!({
            "stage": "processing",
            "current_file": "nota.pdf",
            "processed_files": 2,
            "failed_files": 1,
            "total_files": 4,
            "workers": 2,
            "active_files": ["nota.pdf"],
            "worker_states": [
                {"id": 1, "file": "nota.pdf", "origin": "entrada/nota.pdf"},
                {"id": 2, "file": null, "origin": null}
            ]
        });
        jobs.update_progress(&job_id, progress_from(&update));
        let job = jobs.get(&job_id).unwrap().payload();
        assert_eq!(job["message"], "Processando arquivo: nota.pdf");
        for field in [
            "current_file",
            "processed_files",
            "failed_files",
            "total_files",
            "workers",
            "active_files",
            "worker_states",
        ] {
            assert_eq!(job[field], update[field]);
        }
    }

    #[test]
    fn job_receives_processing_progress() {
        let root = tempfile::tempdir().unwrap();
        let input = root.path().join("input");
        std::fs::create_dir(&input).unwrap();
        std::fs::write(input.join("sample.pdf"), b"invalid PDF").unwrap();
        let deps = WebDeps::new(Config::load_from_root(root.path()), false);
        let job_id = deps.jobs.start(JobKind::Notes, 1, "Fila").unwrap();
        let run = NotesRun {
            source: input,
            upload: None,
            form: NotesForm {
                files: Vec::new(),
                year: None,
                ticker: None,
                sort_by: "name".into(),
                output_format: None,
                orchestration: Some("true".into()),
            },
            total_files: 1,
            demo: false,
            demo_hold: false,
        };
        run_notes_job(&deps, &job_id, run);
        let job = deps.jobs.get(&job_id).unwrap();
        assert_eq!(job.status, JobStatus::Completed);
        assert_eq!(job.failed_files, 1);
    }

    #[test]
    fn upload_name_keeps_only_the_last_component() {
        assert_eq!(upload_name("../../nota.pdf"), Some("nota.pdf"));
        assert_eq!(upload_name("C:\\temp\\nota.pdf"), Some("nota.pdf"));
        for refused in ["", "..", ".", "pasta/", "a/.."] {
            assert_eq!(upload_name(refused), None, "{refused:?}");
        }
    }
}
