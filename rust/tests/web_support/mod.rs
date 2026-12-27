//! Apoio dos testes das rotas: raiz temporária, leitura com barreira e HTTP.

// Cada arquivo de teste usa só uma parte.
#![allow(dead_code)]

use axum::body::Body;
use axum::http::{Request, StatusCode};
use axum::Router;
use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::jobs::{Job, JobManager};
use extrator_notas_corretagem::model::{FileMetrics, Operation};
use extrator_notas_corretagem::pipeline::FileReader;
use extrator_notas_corretagem::web::WebDeps;
use http_body_util::BodyExt;
use serde_json::Value;
use std::io::Cursor;
use std::path::PathBuf;
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};
use tower::ServiceExt;

const LIMIT: Duration = Duration::from_secs(10);

/// Segura a leitura simulada até o teste liberar.
#[derive(Default)]
pub struct Gate {
    state: Mutex<(Vec<PathBuf>, bool)>,
    changed: Condvar,
}

impl Gate {
    pub fn pass(&self, path: PathBuf) {
        let mut state = self.state.lock().unwrap();
        state.0.push(path);
        self.changed.notify_all();
        while !state.1 {
            let (next, timeout) = self.changed.wait_timeout(state, LIMIT).unwrap();
            state = next;
            assert!(!timeout.timed_out(), "a leitura não foi liberada");
        }
    }

    /// Espera a primeira leitura começar e devolve o que ela recebeu.
    pub fn entered(&self) -> PathBuf {
        let mut state = self.state.lock().unwrap();
        while state.0.is_empty() {
            let (next, timeout) = self.changed.wait_timeout(state, LIMIT).unwrap();
            state = next;
            assert!(!timeout.timed_out(), "a leitura não começou");
        }
        state.0[0].clone()
    }

    pub fn reads(&self) -> usize {
        self.state.lock().unwrap().0.len()
    }

    pub fn open(&self) {
        self.state.lock().unwrap().1 = true;
        self.changed.notify_all();
    }
}

pub fn gated_reader(gate: &Arc<Gate>) -> FileReader {
    let gate = Arc::clone(gate);
    Arc::new(move |_config, task| {
        let path = match &task.kind {
            extrator_notas_corretagem::listing::TaskKind::File { path } => path.clone(),
            extrator_notas_corretagem::listing::TaskKind::ZipEntry { zip, .. } => zip.clone(),
        };
        gate.pass(path);
        let operation = Operation {
            data: "10/05/2026".into(),
            ticker: "PETR4".into(),
            operacao: "C".into(),
            quantidade: "10".into(),
            preco: "1.00".into(),
            origem: task.name.clone(),
            arquivo: task.name.clone(),
            pagina: None,
        };
        let metrics = FileMetrics {
            file_name: task.name.clone(),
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
    })
}

/// Servidor sobre uma raiz temporária: nada é gravado no projeto.
pub fn deps(allow_shutdown: bool) -> (tempfile::TempDir, WebDeps) {
    let root = tempfile::tempdir().unwrap();
    std::fs::create_dir_all(root.path().join("resouces")).unwrap();
    let mut deps = WebDeps::new(Config::load_from_root(root.path()), allow_shutdown);
    deps.demo = false;
    // Nenhum teste pode encerrar o próprio processo.
    deps.system_runner = Arc::new(|_| Err("ação não simulada".into()));
    (root, deps)
}

pub fn png() -> Vec<u8> {
    let mut bytes = Cursor::new(Vec::new());
    image::RgbImage::new(4, 4)
        .write_to(&mut bytes, image::ImageFormat::Png)
        .unwrap();
    bytes.into_inner()
}

pub fn upload(uri: &str, files: &[(&str, &str, &[u8])]) -> Request<Body> {
    let boundary = "limite-de-teste";
    let mut body = Vec::new();
    for (field, filename, content) in files {
        let content_type = if filename.ends_with(".png") {
            "image/png"
        } else {
            "application/octet-stream"
        };
        body.extend_from_slice(
            format!(
                "--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\nContent-Type: {content_type}\r\n\r\n"
            )
            .as_bytes(),
        );
        body.extend_from_slice(content);
        body.extend_from_slice(b"\r\n");
    }
    body.extend_from_slice(
        format!(
            "--{boundary}\r\nContent-Disposition: form-data; name=\"orchestration\"\r\n\r\nfalse\r\n--{boundary}--\r\n"
        )
        .as_bytes(),
    );
    Request::builder()
        .method("POST")
        .uri(uri)
        .header(
            "content-type",
            format!("multipart/form-data; boundary={boundary}"),
        )
        .body(Body::from(body))
        .unwrap()
}

pub async fn send(app: &Router, request: Request<Body>) -> (StatusCode, Value) {
    let response = app.clone().oneshot(request).await.unwrap();
    let status = response.status();
    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    let value = serde_json::from_slice(&bytes).unwrap_or(Value::Null);
    (status, value)
}

pub async fn get(app: &Router, uri: &str) -> (StatusCode, Value) {
    let request = Request::builder().uri(uri).body(Body::empty()).unwrap();
    send(app, request).await
}

pub async fn post(app: &Router, uri: &str) -> (StatusCode, Value) {
    let request = Request::builder()
        .method("POST")
        .uri(uri)
        .body(Body::empty())
        .unwrap();
    send(app, request).await
}

pub async fn until(mut ready: impl FnMut() -> bool) {
    let deadline = Instant::now() + LIMIT;
    while !ready() {
        assert!(Instant::now() < deadline, "a condição não aconteceu");
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
}

pub async fn finished(jobs: &JobManager, job_id: &str) -> Job {
    until(|| !jobs.get(job_id).unwrap().status.is_active()).await;
    jobs.get(job_id).unwrap()
}
