//! Reiniciar e Encerrar com a ação simulada: nenhum teste encerra este processo.

mod web_support;

use axum::http::StatusCode;
use axum::Router;
use extrator_notas_corretagem::dividends::extract_dividend_rows;
use extrator_notas_corretagem::jobs::{JobStatus, SystemAction};
use extrator_notas_corretagem::web::{router_with, WebDeps};
use std::sync::{Arc, Mutex};
use web_support::*;

const NOTE: &[(&str, &str, &[u8])] = &[("files", "a.pdf", b"a")];

struct System {
    _root: tempfile::TempDir,
    deps: WebDeps,
    app: Router,
    gate: Arc<Gate>,
    actions: Arc<Mutex<Vec<SystemAction>>>,
}

/// `fails` simula a ação que não consegue reiniciar nem encerrar.
fn system(fails: bool) -> System {
    let (root, mut deps) = deps(true);
    let gate = Arc::new(Gate::default());
    deps.file_reader = Some(gated_reader(&gate));
    let actions = Arc::new(Mutex::new(Vec::new()));
    let recorded = Arc::clone(&actions);
    deps.system_runner = Arc::new(move |action| {
        recorded.lock().unwrap().push(action);
        if fails {
            Err("sem processo novo".into())
        } else {
            Ok(())
        }
    });
    System {
        app: router_with(deps.clone()),
        _root: root,
        deps,
        gate,
        actions,
    }
}

impl System {
    async fn start_note(&self) -> String {
        let (_, started) = send(&self.app, upload("/api/process/start", NOTE)).await;
        self.gate.entered();
        started["job_id"].as_str().unwrap().to_string()
    }

    fn actions(&self) -> Vec<SystemAction> {
        self.actions.lock().unwrap().clone()
    }

    async fn acted(&self) {
        until(|| !self.actions().is_empty()).await;
    }
}

#[tokio::test]
async fn system_routes_are_forbidden_when_not_enabled() {
    let (_root, deps) = deps(false);
    let app = router_with(deps.clone());
    for uri in ["/api/system/reboot", "/api/system/shutdown"] {
        assert_eq!(post(&app, uri).await.0, StatusCode::FORBIDDEN, "{uri}");
    }
    assert!(deps.jobs.app_action().is_none());
}

#[tokio::test]
async fn without_a_job_each_action_runs_right_away() {
    for (uri, action, status_text) in [
        ("/api/system/reboot", SystemAction::Reboot, "rebooting"),
        (
            "/api/system/shutdown",
            SystemAction::Shutdown,
            "shutting_down",
        ),
    ] {
        let system = system(false);
        let (status, body) = post(&system.app, uri).await;
        assert_eq!(status, StatusCode::OK);
        assert_eq!(body["status"], status_text);
        assert!(body["interrupting_job"].is_null());
        system.acted().await;
        assert_eq!(system.actions(), [action]);
        let (_, health) = get(&system.app, "/api/system/health").await;
        if action == SystemAction::Reboot {
            assert_eq!(body["boot_id"], health["boot_id"]);
        }
    }
}

#[tokio::test]
async fn an_active_job_is_stopped_before_the_action_runs() {
    let system = system(false);
    let job_id = system.start_note().await;
    let (status, body) = post(&system.app, "/api/system/reboot").await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body["interrupting_job"], job_id.as_str());

    tokio::time::sleep(std::time::Duration::from_millis(200)).await;
    assert!(system.actions().is_empty(), "agiu com leitura em andamento");
    let (_, current) = get(&system.app, "/api/process/current").await;
    assert_eq!(current["job"]["status"], "cancelling");
    assert_eq!(current["app_action"], "reboot");
    let (status, refused) = send(&system.app, upload("/api/process/start", NOTE)).await;
    assert_eq!(status, StatusCode::CONFLICT);
    assert!(refused["detail"].as_str().unwrap().contains("reiniciando"));

    system.gate.open();
    system.acted().await;
    let job = system.deps.jobs.get(&job_id).unwrap();
    assert_eq!(job.status, JobStatus::Cancelled);
}

#[tokio::test]
async fn a_job_already_writing_finishes_before_the_action() {
    let system = system(false);
    let job_id = system.start_note().await;
    assert!(system.deps.jobs.begin_commit(&job_id));
    let (_, body) = post(&system.app, "/api/system/shutdown").await;
    assert_eq!(body["interrupting_job"], job_id.as_str());
    tokio::time::sleep(std::time::Duration::from_millis(200)).await;
    assert!(system.actions().is_empty());
    system.gate.open();
    system.acted().await;
    let job = system.deps.jobs.get(&job_id).unwrap();
    assert_eq!(job.status, JobStatus::Completed);
}

#[tokio::test]
async fn the_first_action_wins() {
    let system = system(false);
    let job_id = system.start_note().await;
    let (_, first) = post(&system.app, "/api/system/reboot").await;
    let (status, again) = post(&system.app, "/api/system/reboot").await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(again["interrupting_job"], first["interrupting_job"]);
    let (status, other) = post(&system.app, "/api/system/shutdown").await;
    assert_eq!(status, StatusCode::CONFLICT);
    assert!(other["detail"].as_str().unwrap().contains("reiniciando"));
    system.gate.open();
    system.acted().await;
    system.deps.jobs.wait_idle();
    tokio::time::sleep(std::time::Duration::from_millis(100)).await;
    assert_eq!(system.actions(), [SystemAction::Reboot], "{job_id}");
}

#[tokio::test]
async fn a_failed_action_is_reported_and_releases_new_starts() {
    let system = system(true);
    post(&system.app, "/api/system/reboot").await;
    system.acted().await;
    until(|| system.deps.jobs.app_action().is_none()).await;
    let (_, current) = get(&system.app, "/api/process/current").await;
    assert!(current["app_action"].is_null());
    assert_eq!(current["app_action_error"], "sem processo novo");

    system.gate.open();
    let (status, _) = send(&system.app, upload("/api/process/start", NOTE)).await;
    assert_eq!(status, StatusCode::OK);
}

#[test]
fn dividends_are_sorted_by_date_not_by_text() {
    let text = "02/01/2026\nDIVIDENDO PETR4\nS/ 10\nR$ 1,23\n\
                15/12/2025\nDIVIDENDO VALE3\nS/ 5\nR$ 2,00\n\
                01/02/2026\nDIVIDENDO ITSA4\nS/ 7\nR$ 3,00";
    let dates: Vec<String> = extract_dividend_rows(text, "")
        .into_iter()
        .map(|row| row.data)
        .collect();
    assert_eq!(dates, ["15/12/2025", "02/01/2026", "01/02/2026"]);
}
