use axum::body::Body;
use axum::http::{Request, StatusCode};
use extrator_notas_corretagem::dashboard::dashboard_router;
use extrator_notas_corretagem::dividends::extract_dividend_rows;
use extrator_notas_corretagem::web::router;
use http_body_util::BodyExt;
use tower::ServiceExt;

#[tokio::test]
async fn notes_api_health_and_page_controls() {
    let app = router(false);
    let health = app
        .clone()
        .oneshot(Request::builder().uri("/api/system/health").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(health.status(), StatusCode::OK);

    let page = app
        .clone()
        .oneshot(Request::builder().uri("/").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(page.status(), StatusCode::OK);
    let bytes = page.into_body().collect().await.unwrap().to_bytes();
    let html = String::from_utf8(bytes.to_vec()).unwrap();
    assert!(html.contains("Notas de corretagem"));
    assert!(html.contains("Extrato de dividendos"));
    assert!(html.contains("data-testid=\"notes-process-button\""));
    assert!(html.contains("data-testid=\"dividend-process-button\""));
    assert!(html.contains("Drag and drop"));
    assert!(html.contains("class=\"shell\""));
    assert!(html.contains("class=\"hero\""));
    assert!(html.contains("id=\"notes-dropzone\""));
    assert!(html.contains("id=\"dropzone\""));
    assert!(!html.contains("__SERVER_STARTED_AT__"));
    assert!(!html.contains("__ORCHESTRATION_CHECKED__"));

    let shutdown = app
        .oneshot(Request::builder().method("POST").uri("/api/system/shutdown").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(shutdown.status(), StatusCode::FORBIDDEN);
}

#[tokio::test]
async fn dashboard_history_and_page() {
    let app = dashboard_router();
    let page = app
        .clone()
        .oneshot(Request::builder().uri("/").body(Body::empty()).unwrap())
        .await
        .unwrap();
    let html = String::from_utf8(page.into_body().collect().await.unwrap().to_bytes().to_vec()).unwrap();
    assert!(html.contains("Histórico de performance"));
    assert!(html.contains("data-testid=\"theme-toggle\""));
    assert!(html.contains("class=\"shell\""));
    assert!(html.contains("id=\"trend-chart\""));
    assert!(html.contains("id=\"summary-grid\""));

    let api = app
        .oneshot(Request::builder().uri("/api/history?limit=5").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(api.status(), StatusCode::OK);
}

#[test]
fn dividend_ocr_text_builds_rows() {
    let text = "15/05/2026\nDIVIDENDO PETR4\nS/ 10\nR$ 1,23";
    let rows = extract_dividend_rows(text, "");
    assert_eq!(rows.len(), 1);
    assert_eq!(rows[0].ticker, "PETR4");
    assert_eq!(rows[0].valor, "1,23");
}
