mod common;

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::flags::{orchestration_enabled, parse_flag};
use extrator_notas_corretagem::pipeline::process_path;
use std::fs;
use std::sync::{Arc, Mutex};

#[test]
fn flag_precedence_and_parse() {
    assert_eq!(parse_flag(Some("true")), Some(true));
    assert_eq!(parse_flag(Some("nao")), Some(false));
    let config = Config::load();
    assert!(orchestration_enabled(&config, Some(true)));
    assert!(!orchestration_enabled(&config, Some(false)));
}

#[test]
fn sequential_and_parallel_extract_same_fixture() {
    let dir = common::temp_dir();
    common::write_sample_pdf(
        &dir.join("Clear 2025 12.pdf"),
        "04/12/2025",
        "1-BOVESPA C FRACIONARIO PETROBRAS ON 10 12,34 123,40 D",
    );
    let config = Config::load();
    let sequential = process_path(&config, &dir, Some(2025), "name", false, None, None);
    let parallel = process_path(&config, &dir, Some(2025), "name", true, None, None);
    assert_eq!(sequential.len(), parallel.len());
    if !sequential.is_empty() {
        assert_eq!(sequential[0].ticker, parallel[0].ticker);
        assert_eq!(sequential[0].preco, parallel[0].preco);
    }

    let _ = fs::remove_dir_all(dir);
}

#[test]
fn progress_reports_worker_assignments_and_completion() {
    let root = tempfile::tempdir().unwrap();
    let input = root.path().join("input");
    for index in 1..=3 {
        common::write_sample_pdf(
            &input.join(format!("Clear 2025 {index:02}.pdf")),
            "04/12/2025",
            "1-BOVESPA C FRACIONARIO PETROBRAS ON 10 12,34 123,40 D",
        );
    }
    let config = Config::load_from_root(root.path());
    for parallel in [false, true] {
        let events = Arc::new(Mutex::new(Vec::new()));
        let captured = Arc::clone(&events);
        let callback = Arc::new(move |event| captured.lock().unwrap().push(event));
        process_path(&config, &input, None, "name", parallel, Some(callback), None);
        let events = events.lock().unwrap();
        let expected_workers = if parallel { 2 } else { 1 };
        assert_eq!(events[0]["workers"], expected_workers);
        let processing: Vec<_> = events.iter().filter(|event| event["stage"] == "processing").collect();
        assert_eq!(processing.len(), 3);
        for event in processing {
            let states = event["worker_states"].as_array().unwrap();
            let active = event["active_files"].as_array().unwrap();
            assert_eq!(states.len(), expected_workers);
            assert!(active.iter().any(|file| file == &event["current_file"]));
            assert!(states.iter().any(|worker| worker["file"] == event["current_file"]));
        }
        let finished = events.last().unwrap();
        assert_eq!(finished["processed_files"], 3);
        assert_eq!(finished["failed_files"], 0);
        assert_eq!(finished["active_files"].as_array().unwrap().len(), 0);
        assert!(finished["worker_states"].as_array().unwrap().iter().all(|worker| worker["file"].is_null()));
    }
}
