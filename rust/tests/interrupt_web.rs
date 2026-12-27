//! Rotas do contrato C1 com leitura simulada.

mod web_support;

use axum::http::StatusCode;
use extrator_notas_corretagem::jobs::{JobStatus, CANCELLED_MESSAGE};
use extrator_notas_corretagem::web::{router_with, WebDeps};
use serde_json::json;
use std::fs;
use std::path::Path;
use std::sync::Arc;
use web_support::*;

fn entries(folder: &Path) -> usize {
    fs::read_dir(folder).map(|dir| dir.count()).unwrap_or(0)
}

/// Planilhas na pasta de saída (sem as subpastas).
fn exports(deps: &WebDeps) -> usize {
    fs::read_dir(deps.config.output_folder())
        .map(|dir| dir.flatten().filter(|entry| entry.path().is_file()).count())
        .unwrap_or(0)
}

fn gated_deps() -> (tempfile::TempDir, WebDeps, Arc<Gate>) {
    let (root, mut deps) = deps(false);
    let gate = Arc::new(Gate::default());
    deps.file_reader = Some(gated_reader(&gate));
    (root, deps, gate)
}

const TWO_NOTES: &[(&str, &str, &[u8])] = &[("files", "a.pdf", b"a"), ("files", "b.pdf", b"b")];

#[tokio::test]
async fn interrupted_notes_leave_nothing_behind_and_the_next_one_completes() {
    let (_root, deps, gate) = gated_deps();
    let app = router_with(deps.clone());
    let (status, started) = send(&app, upload("/api/process/start", TWO_NOTES)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(started["total_files"], 2);
    let job_id = started["job_id"].as_str().unwrap().to_string();
    let read = gate.entered();

    let (_, current) = get(&app, "/api/process/current").await;
    assert_eq!(current["job"]["job_id"], job_id.as_str());
    assert_eq!(current["job"]["kind"], "notes");
    assert_eq!(current["job"]["status"], "running");
    assert!(current["app_action"].is_null());

    let cancel = format!("/api/process/cancel/{job_id}");
    let (_, answer) = post(&app, &cancel).await;
    assert_eq!(answer["accepted"], true);
    assert_eq!(answer["status"], "cancelling");
    gate.open();
    let job = finished(&deps.jobs, &job_id).await;

    assert_eq!(job.status, JobStatus::Cancelled);
    assert_eq!(job.message, CANCELLED_MESSAGE);
    assert_eq!(gate.reads(), 1);
    assert!(!read.parent().unwrap().exists(), "envio temporário sobrou");
    assert_eq!(exports(&deps), 0);
    assert_eq!(entries(&deps.config.stats_folder()), 0);
    let (_, again) = post(&app, &cancel).await;
    assert_eq!(again["accepted"], true);
    assert_eq!(again["status"], "cancelled");
    assert_eq!(
        post(&app, "/api/process/cancel/nenhum").await.0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        get(&app, "/api/process/status/nenhum").await.0,
        StatusCode::NOT_FOUND
    );

    let (_, next) = send(&app, upload("/api/process/start", TWO_NOTES)).await;
    let next_id = next["job_id"].as_str().unwrap();
    assert_eq!(
        finished(&deps.jobs, next_id).await.status,
        JobStatus::Completed
    );
    let (_, status) = get(&app, &format!("/api/process/status/{next_id}")).await;
    assert_eq!(status["progress_percent"], 100);
    assert!(status["result"]["records_extracted"].as_u64().unwrap() > 0);
    assert_eq!(exports(&deps), 1);
    let (_, late) = post(&app, &format!("/api/process/cancel/{next_id}")).await;
    assert_eq!(late["accepted"], false);
    assert_eq!(late["status"], "completed");
}

#[tokio::test]
async fn every_start_route_is_refused_while_a_job_is_active() {
    let (_root, deps, gate) = gated_deps();
    let input = deps.config.input_folder();
    fs::create_dir_all(&input).unwrap();
    fs::write(input.join("entrada.pdf"), b"x").unwrap();
    let app = router_with(deps.clone());
    let (_, started) = send(&app, upload("/api/process/start", TWO_NOTES)).await;
    gate.entered();

    let image = png();
    let requests = [
        upload("/api/process/start", TWO_NOTES),
        upload("/api/process", TWO_NOTES),
        upload("/api/process/input/start", &[]),
        upload("/api/process-image", &[("file", "a.png", &image)]),
        upload("/api/process-image/start", &[("file", "a.png", &image)]),
    ];
    for request in requests {
        let uri = request.uri().to_string();
        let (status, body) = send(&app, request).await;
        assert_eq!(status, StatusCode::CONFLICT, "{uri}");
        assert_eq!(body["job_id"], started["job_id"], "{uri}");
        assert!(body["detail"].as_str().unwrap().contains("em andamento"));
    }
    gate.open();
    finished(&deps.jobs, started["job_id"].as_str().unwrap()).await;
}

#[tokio::test]
async fn old_route_can_be_interrupted_without_blocking_the_server() {
    let (_root, deps, gate) = gated_deps();
    let app = router_with(deps.clone());
    let waiting = {
        let app = app.clone();
        tokio::spawn(async move { send(&app, upload("/api/process", TWO_NOTES)).await })
    };
    until(|| gate.reads() == 1).await;
    let (_, current) = get(&app, "/api/process/current").await;
    let job_id = current["job"]["job_id"].as_str().unwrap().to_string();
    post(&app, &format!("/api/process/cancel/{job_id}")).await;
    gate.open();

    let (status, body) = waiting.await.unwrap();
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body, json!({"job_id": job_id, "status": "cancelled"}));
    assert_eq!(exports(&deps), 0);
}

#[tokio::test]
async fn a_disconnected_browser_does_not_leave_the_job_open() {
    let (_root, deps, gate) = gated_deps();
    let app = router_with(deps.clone());
    let request = {
        let app = app.clone();
        tokio::spawn(async move { send(&app, upload("/api/process", TWO_NOTES)).await })
    };
    until(|| gate.reads() == 1).await;
    let read = gate.entered();
    request.abort();
    assert!(request.await.unwrap_err().is_cancelled());
    gate.open();

    let job_id = deps.jobs.current().unwrap().job_id;
    let job = finished(&deps.jobs, &job_id).await;
    assert_eq!(job.status, JobStatus::Completed);
    assert!(!read.parent().unwrap().exists(), "envio temporário sobrou");
}

#[tokio::test]
async fn interrupted_image_discards_the_result_and_bad_images_create_no_job() {
    let (_root, mut deps) = deps(false);
    let gate = Arc::new(Gate::default());
    let reading = Arc::clone(&gate);
    deps.image_reader = Arc::new(move |_, _| {
        reading.pass(Default::default());
        Ok(json!({"message": "ok", "records_extracted": 1}))
    });
    let app = router_with(deps.clone());

    let bad = upload("/api/process-image/start", &[("file", "a.png", b"nada")]);
    let (status, body) = send(&app, bad).await;
    assert_eq!(status, StatusCode::BAD_REQUEST);
    assert!(body["detail"]
        .as_str()
        .unwrap()
        .starts_with("Imagem inválida"));
    let text = upload("/api/process-image", &[("file", "a.txt", b"")]);
    assert_eq!(send(&app, text).await.0, StatusCode::BAD_REQUEST);
    assert!(deps.jobs.current().is_none());

    let image = png();
    let (status, started) = send(
        &app,
        upload("/api/process-image/start", &[("file", "a.png", &image)]),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(started["total_files"], 1);
    let job_id = started["job_id"].as_str().unwrap();
    gate.entered();
    post(&app, &format!("/api/process/cancel/{job_id}")).await;
    let (_, running) = get(&app, &format!("/api/process/status/{job_id}")).await;
    assert_eq!(running["status"], "cancelling");
    assert_eq!(running["kind"], "image");
    gate.open();
    let job = finished(&deps.jobs, job_id).await;
    assert_eq!(job.status, JobStatus::Cancelled);
    assert!(job.result.is_none());
}

#[tokio::test]
async fn read_failures_and_panics_end_the_job_as_failed() {
    let (_root, mut deps) = deps(false);
    deps.image_reader = Arc::new(|_, _| Err("sem motor de leitura".into()));
    deps.file_reader = Some(Arc::new(|_, _| panic!("leitura quebrou")));
    let app = router_with(deps.clone());
    let image = png();

    let request = upload("/api/process-image", &[("file", "a.png", &image)]);
    let (status, body) = send(&app, request).await;
    assert_eq!(status, StatusCode::INTERNAL_SERVER_ERROR);
    assert_eq!(body["detail"], "sem motor de leitura");

    // Nas notas, o pânico perde só o arquivo; o processamento conclui.
    let (status, body) = send(&app, upload("/api/process", TWO_NOTES)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body["records_extracted"], 0);
    let job = deps.jobs.current().unwrap();
    assert_eq!(job.status, JobStatus::Completed);
    assert_eq!(job.failed_files, 2);

    deps.image_reader = Arc::new(|_, _| panic!("imagem quebrou"));
    let app = router_with(deps.clone());
    let request = upload("/api/process-image", &[("file", "a.png", &image)]);
    let (status, body) = send(&app, request).await;
    assert_eq!(status, StatusCode::INTERNAL_SERVER_ERROR);
    assert!(body["detail"].as_str().unwrap().contains("imagem quebrou"));
    assert_eq!(deps.jobs.current().unwrap().status, JobStatus::Failed);
    assert!(!deps.jobs.has_active_job());
}

#[tokio::test]
async fn uploaded_names_cannot_leave_the_temporary_folder_and_input_is_kept() {
    let (_root, deps, gate) = gated_deps();
    let input = deps.config.input_folder();
    fs::create_dir_all(&input).unwrap();
    fs::write(input.join("entrada.pdf"), b"x").unwrap();
    let app = router_with(deps.clone());

    let request = upload(
        "/api/process/start",
        &[("files", "../../fora.pdf", b"x"), ("files", "pasta/", b"x")],
    );
    let (_, started) = send(&app, request).await;
    assert_eq!(started["total_files"], 1);
    let read = gate.entered();
    assert_eq!(read.file_name().unwrap(), "fora.pdf");
    let folder = read
        .parent()
        .unwrap()
        .file_name()
        .unwrap()
        .to_string_lossy();
    assert!(folder.starts_with("extrator_web_"));
    let only_folder = upload("/api/process/start", &[("files", "pasta.pdf/", b"x")]);
    assert_eq!(send(&app, only_folder).await.0, StatusCode::BAD_REQUEST);
    gate.open();
    finished(&deps.jobs, started["job_id"].as_str().unwrap()).await;

    let (_, from_input) = send(&app, upload("/api/process/input/start", &[])).await;
    let job_id = from_input["job_id"].as_str().unwrap();
    post(&app, &format!("/api/process/cancel/{job_id}")).await;
    finished(&deps.jobs, job_id).await;
    assert!(input.join("entrada.pdf").is_file());
}

#[tokio::test]
async fn demo_mode_holds_the_interrupt_files_until_the_stop() {
    let (_root, mut deps) = deps(false);
    deps.demo = true;
    let app = router_with(deps.clone());

    let request = upload(
        "/api/process/start",
        &[("files", "e2e_interrupt.pdf", b"x")],
    );
    let (_, started) = send(&app, request).await;
    let job_id = started["job_id"].as_str().unwrap();
    until(|| {
        deps.jobs
            .get(job_id)
            .unwrap()
            .message
            .contains("e2e_sample")
    })
    .await;
    post(&app, &format!("/api/process/cancel/{job_id}")).await;
    assert_eq!(
        finished(&deps.jobs, job_id).await.status,
        JobStatus::Cancelled
    );
    assert_eq!(exports(&deps), 0);

    let request = upload("/api/process-image", &[("file", "e2e_sample.png", &png())]);
    let (status, body) = send(&app, request).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body["records_extracted"], 3);
    assert_eq!(body["preview_rows"][0]["Ticker"], "VALE3");
}
