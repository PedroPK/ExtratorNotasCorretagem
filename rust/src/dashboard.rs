//! Dashboard HTTP do histórico de execuções.

use crate::config::Config;
use crate::pages::dashboard_page;
use crate::stats::build_history_payload;
use axum::extract::{Query, State};
use axum::response::Html;
use axum::routing::get;
use axum::{Json, Router};
use serde::Deserialize;
use serde_json::Value;
use std::net::SocketAddr;
use tokio::net::TcpListener;

#[derive(Clone)]
struct DashState {
    config: Config,
}

#[derive(Deserialize)]
struct HistoryQuery {
    limit: Option<usize>,
}

pub fn dashboard_router() -> Router {
    let state = DashState { config: Config::load() };
    Router::new()
        .route("/", get(index))
        .route("/api/history", get(history))
        .with_state(state)
}

async fn index() -> Html<String> {
    Html(dashboard_page())
}

async fn history(State(state): State<DashState>, Query(query): Query<HistoryQuery>) -> Json<Value> {
    let limit = query.limit.unwrap_or(20).clamp(1, 200);
    Json(build_history_payload(&state.config, limit))
}

pub async fn serve_dashboard(host: &str, port: u16, open_browser: bool) {
    let app = dashboard_router();
    let addr: SocketAddr = format!("{host}:{port}").parse().unwrap_or_else(|_| SocketAddr::from(([127, 0, 0, 1], port)));
    if open_browser {
        let url = format!("http://{host}:{port}");
        std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_secs(1));
            #[cfg(windows)]
            {
                let _ = std::process::Command::new("cmd").args(["/C", "start", "", &url]).spawn();
            }
        });
    }
    let listener = TcpListener::bind(addr).await.expect("bind dashboard");
    axum::serve(listener, app).await.expect("serve dashboard");
}
