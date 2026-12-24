mod common;

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::dedup::{deduplicar_operacoes_sobrepostas, filter_by_ticker, sort_by_date};
use extrator_notas_corretagem::export::{export_operations, tree_rows};
use extrator_notas_corretagem::extract::{extract_operations_from_text, process_pdf_path};
use extrator_notas_corretagem::model::Operation;
use extrator_notas_corretagem::numbers::normalize_number;
use extrator_notas_corretagem::ticker::extract_ticker_from_cells;
use std::collections::HashMap;
use std::fs;

fn sample_op(data: &str, ticker: &str, origem: &str, pagina: i32) -> Operation {
    Operation {
        data: data.into(),
        ticker: ticker.into(),
        operacao: "C".into(),
        quantidade: "1".into(),
        preco: "10.00".into(),
        origem: origem.into(),
        arquivo: origem.into(),
        pagina: Some(pagina),
    }
}

#[test]
fn brazilian_numbers_and_ticker_mapping() {
    assert_eq!(normalize_number("1.234,56"), "1234.56");
    let mapping = HashMap::from([("PORTO SEGURO ON".into(), "PSSA3".into())]);
    assert_eq!(
        extract_ticker_from_cells(&["PORTO SEGURO ON NM".into()], &mapping).as_deref(),
        Some("PSSA3")
    );
    assert_eq!(
        extract_ticker_from_cells(&["HGLG11".into()], &mapping).as_deref(),
        Some("HGLG11")
    );
}

#[test]
fn text_extraction_dedup_filter_and_sort() {
    let mapping = HashMap::from([("PETROBRAS ON".into(), "PETR3".into())]);
    let ops = extract_operations_from_text(
        "1-BOVESPA C FRACIONARIO PETROBRAS ON 10 12,34 123,40 D",
        "04/12/2025",
        &mapping,
    );
    assert_eq!(ops.len(), 1);
    assert_eq!(ops[0].ticker, "PETR3");
    assert_eq!(ops[0].quantidade, "10");
    assert_eq!(ops[0].preco, "12.34");

    let first = sample_op("04/12/2025", "PETR3", "a.pdf", 1);
    let continuation = sample_op("04/12/2025", "VALE3", "a.pdf", 2);
    let other = sample_op("04/12/2025", "PETR3", "b.pdf", 1);
    let kept = deduplicar_operacoes_sobrepostas(&[first, continuation, other]);
    assert_eq!(kept.len(), 2);

    let mut rows = vec![
        sample_op("05/12/2025", "VALE3", "a.pdf", 1).exportable(),
        sample_op("04/12/2025", "PETR3", "a.pdf", 1).exportable(),
    ];
    sort_by_date(&mut rows);
    assert_eq!(rows[0].data, "04/12/2025");
    let filtered = filter_by_ticker(rows, Some("petr3"));
    assert_eq!(filtered.len(), 1);
}

#[test]
fn export_csv_json_xlsx_keep_useful_content() {
    let dir = common::temp_dir();
    fs::create_dir_all(dir.join("resouces")).unwrap();
    fs::write(
        dir.join("resouces").join("application.properties"),
        "output.folder=out\noutput.format=xlsx\n",
    )
    .unwrap();
    let config = Config::load_from_root(&dir);
    let rows = vec![sample_op("04/12/2025", "PETR3", "a.pdf", 1).exportable()];
    let csv = export_operations(&config, &rows, Some("csv"), None).unwrap();
    let json = export_operations(&config, &rows, Some("json"), None).unwrap();
    let xlsx = export_operations(&config, &rows, Some("xlsx"), None).unwrap();
    let csv_text = fs::read_to_string(&csv).unwrap();
    assert!(csv_text.contains("PETR3"));
    let json_text = fs::read_to_string(&json).unwrap();
    assert!(json_text.contains("PETR3"));
    assert!(xlsx.exists());
    let tree = tree_rows(&rows);
    assert_eq!(tree[0][7], "10,00");
}

#[test]
fn pdf_fixture_extracts_operation() {
    let dir = common::temp_dir();
    let pdf = dir.join("Clear 2025 12.pdf");
    common::write_sample_pdf(
        &pdf,
        "04/12/2025",
        "1-BOVESPA C FRACIONARIO PETROBRAS ON 10 12,34 123,40 D",
    );
    let config = Config::load();
    let (ops, metrics) = process_pdf_path(&config, &pdf, None);
    assert!(metrics.page_count >= 1);
    assert!(!ops.is_empty(), "a fixture precisa produzir operação: {metrics:?}");
    assert_eq!(ops[0].data, "04/12/2025");
}
