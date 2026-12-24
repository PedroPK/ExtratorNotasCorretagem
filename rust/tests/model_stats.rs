mod common;

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::model::Operation;
use extrator_notas_corretagem::stats::{build_execution_stats, finalize_execution_stats, write_execution_stats};

#[test]
fn operation_keeps_export_columns() {
    let op = Operation {
        data: "04/12/2025".into(),
        ticker: "PSSA3".into(),
        operacao: "C".into(),
        quantidade: "1".into(),
        preco: "48.82".into(),
        origem: "a.pdf".into(),
        arquivo: "a.pdf".into(),
        pagina: Some(1),
    };
    let exported = op.exportable();
    assert_eq!(exported.data, "04/12/2025");
    assert_eq!(exported.ticker, "PSSA3");
    assert!(exported.origem.is_empty());
}

#[test]
fn execution_json_identifies_rust_and_keeps_totals() {
    let dir = common::temp_dir();
    let config = Config::load();
    let _ = config.stats_folder();
    let mut stats = build_execution_stats("entrada", Some(2025), "name");
    stats.totals.processed_files = 1;
    stats.totals.pages_processed = 2;
    stats.totals.records_extracted = 3;
    finalize_execution_stats(&mut stats, "completed");
    assert_eq!(stats.implementation, "rust");
    assert_eq!(stats.status, "completed");
    assert!(stats.totals.elapsed_seconds >= 0.0);
    let json = serde_json::to_value(&stats).unwrap();
    assert_eq!(json["implementation"], "rust");
    assert!(json["totals"]["elapsed_seconds"].is_number());
    assert!(json["totals"]["avg_seconds_per_pdf"].is_number());
    let _ = dir;
    let _ = write_execution_stats;
}
