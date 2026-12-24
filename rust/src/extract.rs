//! Extração de operações a partir do texto das páginas.

use crate::config::Config;
use crate::model::{FileMetrics, Operation};
use crate::numbers::normalize_number;
use crate::pdf::{extract_pages_from_bytes, extract_pages_from_path};
use crate::stats::round_metric;
use crate::ticker::extract_ticker_from_cells;
use regex::Regex;
use std::collections::HashMap;
use std::path::Path;
use std::sync::OnceLock;
use std::time::Instant;

fn date_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(\d{2}/\d{2}/\d{4})").unwrap())
}

fn bovespa_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(?i)1-BOVESPA\s+([CV])\s+(\w+)\s+(.+?)\s+#?\s*(\d+)\s+([\d.,]+)\s+([\d.,]+)\s+([DC])").unwrap()
    })
}

pub fn extract_operations_from_text(
    text: &str,
    data_pregao: &str,
    mapping: &HashMap<String, String>,
) -> Vec<Operation> {
    let mut operations = Vec::new();
    if !text.contains("1-BOVESPA") && !text.to_uppercase().contains("1-BOVESPA") {
        return operations;
    }
    for caps in bovespa_re().captures_iter(text) {
        let operacao = caps.get(1).map(|m| m.as_str().to_uppercase()).unwrap_or_default();
        let ativo = caps.get(3).map(|m| m.as_str().trim().to_string()).unwrap_or_default();
        let qty = caps.get(4).map(|m| m.as_str()).unwrap_or("");
        let price = caps.get(5).map(|m| m.as_str()).unwrap_or("");
        let Some(ticker) = extract_ticker_from_cells(&[ativo], mapping) else {
            continue;
        };
        let quantidade = normalize_number(qty);
        let preco = normalize_number(price);
        if quantidade.is_empty() || preco.is_empty() {
            continue;
        }
        operations.push(Operation {
            data: data_pregao.to_string(),
            ticker,
            operacao,
            quantidade,
            preco,
            origem: String::new(),
            arquivo: String::new(),
            pagina: None,
        });
    }
    operations
}

pub fn process_pdf_path(
    config: &Config,
    path: &Path,
    origem: Option<&str>,
) -> (Vec<Operation>, FileMetrics) {
    let name = path
        .file_name()
        .map(|n| n.to_string_lossy().to_string())
        .unwrap_or_else(|| "pdf".into());
    match std::fs::read(path) {
        Ok(bytes) => process_pdf_bytes(config, &bytes, &name, origem.unwrap_or(&path.to_string_lossy())),
        Err(error) => (
            Vec::new(),
            FileMetrics {
                file_name: name,
                status: "file_not_found".into(),
                page_count: 0,
                records_extracted: 0,
                elapsed_seconds: 0.0,
                avg_seconds_per_page: 0.0,
                avg_seconds_per_record: 0.0,
                pages: vec![],
                error: Some(error.to_string()),
            },
        ),
    }
}

pub fn process_pdf_bytes(
    config: &Config,
    bytes: &[u8],
    file_name: &str,
    origem: &str,
) -> (Vec<Operation>, FileMetrics) {
    let started = Instant::now();
    let mapping = config.ticker_mapping();
    let password = config.pdf_password();
    let pages = match extract_pages_from_bytes(bytes, password.as_deref()) {
        Ok(pages) => pages,
        Err(_) => match extract_pages_from_path(Path::new(file_name), password.as_deref()) {
            Ok(pages) => pages,
            Err(error) => {
                return (
                    Vec::new(),
                    FileMetrics {
                        file_name: file_name.to_string(),
                        status: "error".into(),
                        page_count: 0,
                        records_extracted: 0,
                        elapsed_seconds: round_metric(started.elapsed().as_secs_f64()),
                        avg_seconds_per_page: 0.0,
                        avg_seconds_per_record: 0.0,
                        pages: vec![],
                        error: Some(error),
                    },
                );
            }
        },
    };

    let mut operations = Vec::new();
    let mut page_metrics = Vec::new();
    for page in &pages {
        let page_started = Instant::now();
        let data = date_re()
            .captures(&page.text)
            .and_then(|caps| caps.get(1))
            .map(|m| m.as_str().to_string())
            .unwrap_or_default();
        let mut page_ops = if data.is_empty() {
            Vec::new()
        } else {
            extract_operations_from_text(&page.text, &data, &mapping)
        };
        for op in &mut page_ops {
            op.origem = origem.to_string();
            op.arquivo = file_name.to_string();
            op.pagina = Some(page.page_number);
        }
        let count = page_ops.len() as i64;
        operations.extend(page_ops);
        page_metrics.push(serde_json::json!({
            "page_number": page.page_number,
            "records_extracted": count,
            "elapsed_seconds": round_metric(page_started.elapsed().as_secs_f64()),
        }));
    }

    let elapsed = started.elapsed().as_secs_f64();
    let records = operations.len() as i64;
    let page_count = pages.len() as i64;
    let status = if records > 0 { "success" } else { "warning" };
    (
        operations,
        FileMetrics {
            file_name: file_name.to_string(),
            status: status.into(),
            page_count,
            records_extracted: records,
            elapsed_seconds: round_metric(elapsed),
            avg_seconds_per_page: round_metric(if page_count > 0 { elapsed / page_count as f64 } else { 0.0 }),
            avg_seconds_per_record: round_metric(if records > 0 { elapsed / records as f64 } else { 0.0 }),
            pages: page_metrics,
            error: None,
        },
    )
}
