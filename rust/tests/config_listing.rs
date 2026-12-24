mod common;

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::listing::{extract_year_from_filename, montar_tarefas, should_process_file};
use std::fs;

#[test]
fn config_reads_application_properties() {
    let config = Config::load();
    assert!(config.input_folder().ends_with("inputNotasCorretagem") || config.get("input.folder").is_some());
    assert!(!config.ticker_mapping().is_empty());
}

#[test]
fn year_filter_and_listing_follow_filename() {
    assert_eq!(extract_year_from_filename("Clear 2025 12 Dezembro.pdf"), Some(2025));
    assert!(should_process_file("Clear 2025 12.pdf", Some(2025)));
    assert!(!should_process_file("Clear 2024 12.pdf", Some(2025)));
    assert!(!should_process_file("nota.pdf", Some(2025)));

    let dir = common::temp_dir();
    common::write_sample_pdf(&dir.join("Clear 2025 01.pdf"), "04/12/2025", "1-BOVESPA C VISTA PETROBRAS ON 10 12,34 123,40 D");
    common::write_sample_pdf(&dir.join("Clear 2024 01.pdf"), "04/12/2024", "1-BOVESPA C VISTA PETROBRAS ON 10 12,34 123,40 D");
    let batch = montar_tarefas(&dir, Some(2025), "name");
    assert_eq!(batch.tasks.len(), 1);
    assert_eq!(batch.ignored, 1);
    let _ = fs::remove_dir_all(dir);
}
