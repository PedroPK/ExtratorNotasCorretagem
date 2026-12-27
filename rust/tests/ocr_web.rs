//! A falha da leitura real chega à tela com o motivo (Mac e Linux).
#![cfg(not(windows))]

mod web_support;

use axum::http::StatusCode;
use extrator_notas_corretagem::jobs::JobStatus;
use extrator_notas_corretagem::ocr_assets::{DIR_VARIABLE, PREPARE_COMMAND};
use extrator_notas_corretagem::web::router_with;
use web_support::*;

/// Só este teste deste arquivo chega à leitura; o outro para na validação.
#[tokio::test]
async fn unprepared_reading_fails_the_job_and_answers_500_with_the_reason() {
    let (_root, deps) = deps(false);
    let empty = tempfile::tempdir().unwrap();
    std::env::set_var(DIR_VARIABLE, empty.path());
    let app = router_with(deps.clone());
    let image = png();

    let request = upload("/api/process-image", &[("file", "a.png", &image)]);
    let (status, body) = send(&app, request).await;
    assert_eq!(status, StatusCode::INTERNAL_SERVER_ERROR);
    let detail = body["detail"].as_str().unwrap();
    assert!(detail.contains(PREPARE_COMMAND), "{detail}");

    let request = upload("/api/process-image/start", &[("file", "a.png", &image)]);
    let (status, started) = send(&app, request).await;
    assert_eq!(status, StatusCode::OK);
    let job = finished(&deps.jobs, started["job_id"].as_str().unwrap()).await;
    assert_eq!(job.status, JobStatus::Failed);
    assert!(job.error.unwrap().contains(PREPARE_COMMAND));
    assert!(job.result.is_none());
}

#[tokio::test]
async fn an_invalid_image_answers_400_and_creates_no_job() {
    let (_root, deps) = deps(false);
    let app = router_with(deps.clone());

    let request = upload("/api/process-image", &[("file", "a.png", b"nada")]);
    let (status, body) = send(&app, request).await;

    assert_eq!(status, StatusCode::BAD_REQUEST);
    let detail = body["detail"].as_str().unwrap();
    assert!(detail.starts_with("Imagem inválida"), "{detail}");
    assert!(deps.jobs.current().is_none());
}
