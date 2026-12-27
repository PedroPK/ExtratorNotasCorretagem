//! Limite de envio: aceita acima dos 2 MB padrão do axum e explica quando passa de 50 MB.

mod web_support;

use axum::http::StatusCode;
use extrator_notas_corretagem::web::router_with;
use web_support::*;

const MB: usize = 1024 * 1024;

#[tokio::test]
async fn files_above_the_framework_default_are_accepted() {
    let (_root, deps) = deps(false);
    let app = router_with(deps.clone());
    let pdf = vec![b'x'; 3 * MB];

    let request = upload("/api/process/start", &[("files", "a.pdf", &pdf)]);
    let (status, body) = send(&app, request).await;

    assert_eq!(status, StatusCode::OK, "{body}");
    finished(&deps.jobs, body["job_id"].as_str().unwrap()).await;
}

#[tokio::test]
async fn uploads_above_the_limit_say_the_size_is_the_reason() {
    let (_root, deps) = deps(false);
    let app = router_with(deps.clone());
    let big = vec![b'x'; 51 * MB];

    for (uri, field, name) in [
        ("/api/process/start", "files", "a.pdf"),
        ("/api/process-image", "file", "a.png"),
    ] {
        let (status, body) = send(&app, upload(uri, &[(field, name, &big)])).await;

        assert_eq!(status, StatusCode::BAD_REQUEST, "{uri}");
        let detail = body["detail"].as_str().unwrap();
        assert!(detail.contains("50 MB"), "{uri}: {detail}");
    }
    assert!(deps.jobs.current().is_none());
}
