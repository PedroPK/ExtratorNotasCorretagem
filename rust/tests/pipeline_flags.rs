mod common;

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::flags::{orchestration_enabled, parse_flag};
use extrator_notas_corretagem::pipeline::process_path;
use std::fs;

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
