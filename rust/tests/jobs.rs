use extrator_notas_corretagem::jobs::{
    JobKind, JobManager, JobNotFound, JobStatus, Outcome, Progress, StartError, SystemAction,
    CANCELLED_MESSAGE,
};
use serde_json::json;
use std::sync::mpsc;
use std::sync::Arc;
use std::time::Duration;

fn running() -> (JobManager, String) {
    let manager = JobManager::new();
    let job_id = manager.start(JobKind::Notes, 3, "Fila criada.").unwrap();
    assert!(manager.mark_running(&job_id, "Iniciando"));
    (manager, job_id)
}

fn completed() -> Outcome {
    Outcome::Completed {
        result: json!({"records_extracted": 1}),
        message: "ok".into(),
    }
}

#[test]
fn only_one_job_is_active_at_a_time() {
    let (manager, job_id) = running();
    let refused = manager.start(JobKind::Image, 1, "outro").unwrap_err();
    assert_eq!(
        refused,
        StartError::Busy {
            job_id: job_id.clone()
        }
    );
    manager.finish(&job_id, completed());
    let next = manager.start(JobKind::Image, 1, "outro").unwrap();
    assert_eq!(manager.current().unwrap().job_id, next);
    assert_eq!(manager.get(&job_id).unwrap().status, JobStatus::Completed);
}

#[test]
fn accepted_stop_wins_over_completion_and_failure() {
    for outcome in [
        completed(),
        Outcome::Failed {
            error: "quebrou".into(),
            message: "Falha".into(),
        },
    ] {
        let (manager, job_id) = running();
        assert_eq!(manager.request_stop(&job_id), Ok(true));
        assert_eq!(manager.request_stop(&job_id), Ok(true));
        assert!(manager.stop_requested(&job_id));
        assert!(!manager.begin_commit(&job_id));
        manager.finish(&job_id, outcome);
        let job = manager.get(&job_id).unwrap();
        assert_eq!(job.status, JobStatus::Cancelled);
        assert_eq!(job.message, CANCELLED_MESSAGE);
        assert!(job.result.is_none() && job.error.is_none());
        assert_eq!(manager.request_stop(&job_id), Ok(true));
    }
}

#[test]
fn stop_after_the_point_of_no_return_is_refused() {
    let (manager, job_id) = running();
    assert!(manager.begin_commit(&job_id));
    assert!(manager.begin_commit(&job_id));
    assert_eq!(manager.request_stop(&job_id), Ok(false));
    assert_eq!(manager.get(&job_id).unwrap().status, JobStatus::Running);
    manager.finish(&job_id, completed());
    assert_eq!(manager.request_stop(&job_id), Ok(false));
    assert_eq!(manager.get(&job_id).unwrap().status, JobStatus::Completed);
    assert_eq!(manager.request_stop("nenhum"), Err(JobNotFound));
}

#[test]
fn stop_while_queued_is_not_undone_by_the_worker() {
    let manager = JobManager::new();
    let job_id = manager.start(JobKind::Notes, 1, "Fila").unwrap();
    assert_eq!(manager.request_stop(&job_id), Ok(true));
    assert!(!manager.mark_running(&job_id, "Iniciando"));
    manager.update_progress(
        &job_id,
        Progress {
            message: Some("Processando".into()),
            processed_files: Some(1),
            ..Progress::default()
        },
    );
    let job = manager.get(&job_id).unwrap();
    assert_eq!(job.status, JobStatus::Cancelling);
    assert_ne!(job.message, "Processando");
    assert_eq!(job.processed_files, 1);
}

#[test]
fn fail_stop_is_the_only_way_from_cancelling_to_failed() {
    let (manager, job_id) = running();
    assert!(!manager.fail_stop(&job_id, "sem parada pedida"));
    manager.request_stop(&job_id).unwrap();
    assert!(manager.fail_stop(&job_id, "limpeza quebrou"));
    let job = manager.get(&job_id).unwrap();
    assert_eq!(job.status, JobStatus::Failed);
    assert_eq!(job.error.as_deref(), Some("limpeza quebrou"));
    assert!(!manager.has_active_job());
}

#[test]
fn system_action_blocks_new_starts_until_released() {
    let (manager, job_id) = running();
    let first = manager.block_starts(SystemAction::Reboot).unwrap();
    assert!(first.created);
    assert_eq!(first.interrupting_job.as_deref(), Some(job_id.as_str()));
    let again = manager.block_starts(SystemAction::Reboot).unwrap();
    assert!(!again.created);
    assert_eq!(again.interrupting_job, first.interrupting_job);
    assert!(manager.block_starts(SystemAction::Shutdown).is_err());
    assert!(matches!(
        manager.start(JobKind::Notes, 1, "x"),
        Err(StartError::Stopping { .. })
    ));

    manager.finish(&job_id, completed());
    manager.unblock_starts(Some("sem processo".into()));
    assert_eq!(manager.app_action_error().as_deref(), Some("sem processo"));
    assert!(manager.app_action().is_none());
    assert!(manager.start(JobKind::Notes, 1, "x").is_ok());
    manager.block_starts(SystemAction::Shutdown).unwrap();
    assert!(manager.app_action_error().is_none());
}

#[test]
fn wait_idle_returns_only_after_the_job_ends() {
    let (manager, job_id) = running();
    let manager = Arc::new(manager);
    let (done, waiting) = mpsc::channel();
    let waiter = Arc::clone(&manager);
    std::thread::spawn(move || {
        waiter.wait_idle();
        done.send(()).unwrap();
    });
    assert!(waiting.recv_timeout(Duration::from_millis(200)).is_err());
    manager.finish(&job_id, completed());
    waiting.recv_timeout(Duration::from_secs(5)).unwrap();
}

#[test]
fn payload_follows_the_contract() {
    let (manager, job_id) = running();
    manager.update_progress(
        &job_id,
        Progress {
            processed_files: Some(1),
            current_file: Some("a.pdf".into()),
            workers: Some(2),
            active_files: Some(vec!["a.pdf".into()]),
            worker_states: Some(vec![json!({"id": 1})]),
            ..Progress::default()
        },
    );
    let payload = manager.get(&job_id).unwrap().payload();
    assert_eq!(payload["kind"], "notes");
    assert_eq!(payload["phase"], "processing");
    assert_eq!(payload["status"], "running");
    assert_eq!(payload["progress_percent"], 33);
    assert_eq!(payload["active_files"][0], "a.pdf");
    assert!(payload["result"].is_null() && payload["error"].is_null());

    manager.finish(&job_id, completed());
    let done = manager.get(&job_id).unwrap().payload();
    assert_eq!(done["current_file"], "");
    assert_eq!(done["workers"], 0);
    assert_eq!(done["result"]["records_extracted"], 1);
}
