//! Parser do extrato de dividendos a partir do texto OCR.

use crate::numbers::{normalize_decimal, normalize_qty};
use chrono::{Local, NaiveDate};
use regex::Regex;
use serde::Serialize;
use std::sync::OnceLock;

#[derive(Debug, Clone, Serialize, PartialEq, Eq)]
pub struct DividendRow {
    #[serde(rename = "Data")]
    pub data: String,
    #[serde(rename = "Ticker")]
    pub ticker: String,
    #[serde(rename = "Tipo")]
    pub tipo: String,
    #[serde(rename = "Quantidade")]
    pub quantidade: String,
    #[serde(rename = "Valor Recebido")]
    pub valor: String,
}

fn ticker_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\b([A-Z]{4}\d{1,2})\b").unwrap())
}
fn date_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(\d{2}[/-]\d{2}[/-]\d{2,4})").unwrap())
}
fn value_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)R\$\s*([\d.,]+)").unwrap())
}
fn qty_s_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)S/\s*(\d[\d.,]*)").unwrap())
}
fn before_r_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)([\d.,]+)\s+R\$").unwrap())
}

fn number_only_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"^[\d.,]+$").unwrap())
}

pub fn normalize_date(text: &str) -> String {
    let raw = text.trim();
    if raw.is_empty() {
        return String::new();
    }
    if let Some(caps) = Regex::new(r"(\d{2})[/-](\d{2})[/-](\d{2,4})")
        .unwrap()
        .captures(raw)
    {
        let day = caps.get(1).unwrap().as_str();
        let month = caps.get(2).unwrap().as_str();
        let mut year = caps.get(3).unwrap().as_str().to_string();
        if year.len() == 2 {
            year = format!("20{year}");
        }
        return format!("{day}/{month}/{year}");
    }
    raw.to_string()
}

pub fn extract_dividend_rows(ocr_text: &str, fallback_date: &str) -> Vec<DividendRow> {
    let lines: Vec<String> = ocr_text
        .lines()
        .map(|line| line.trim().to_string())
        .filter(|line| !line.is_empty())
        .collect();
    let mut records = Vec::new();
    let mut active_date = normalize_date(fallback_date);
    if active_date.is_empty() {
        for line in &lines {
            if line.eq_ignore_ascii_case("hoje") {
                active_date = Local::now().format("%d/%m/%Y").to_string();
                break;
            }
            if let Some(caps) = date_re().captures(line) {
                active_date = normalize_date(caps.get(1).unwrap().as_str());
                break;
            }
        }
    }

    let mut i = 0;
    while i < lines.len() {
        let line = &lines[i];
        if line.eq_ignore_ascii_case("hoje") {
            active_date = Local::now().format("%d/%m/%Y").to_string();
        } else if let Some(caps) = date_re().captures(line) {
            active_date = normalize_date(caps.get(1).unwrap().as_str());
        }

        let upper = line.to_uppercase();
        if upper.contains("DIVID") || upper.contains("REND") || upper.contains("JCP") {
            let mut window = vec![line.clone()];
            let mut j = i + 1;
            while j < lines.len() && window.len() < 6 {
                let next = &lines[j];
                if date_re().is_match(next) || next.eq_ignore_ascii_case("hoje") {
                    break;
                }
                let next_upper = next.to_uppercase();
                if next_upper.contains("DIVID")
                    || next_upper.contains("REND")
                    || next_upper.contains("JCP")
                {
                    break;
                }
                window.push(next.clone());
                j += 1;
            }
            let window_text = window.join(" ");
            if let (Some(ticker_caps), Some(value_caps)) = (
                ticker_re().captures(&window_text),
                value_re().captures(&window_text),
            ) {
                let ticker = ticker_caps.get(1).unwrap().as_str().to_uppercase();
                let value_text =
                    normalize_decimal(value_caps.get(1).unwrap().as_str(), 2).replace('.', ",");
                let mut qty = String::new();
                if let Some(caps) = qty_s_re().captures(&window_text) {
                    qty = normalize_qty(caps.get(1).unwrap().as_str());
                }
                if qty.is_empty() {
                    if let Some(caps) = before_r_re().captures(&window_text) {
                        qty = normalize_qty(caps.get(1).unwrap().as_str());
                    }
                }
                if qty.is_empty() {
                    for item in &window {
                        if number_only_re().is_match(item) && !item.to_uppercase().contains("R$") {
                            qty = normalize_qty(item);
                            break;
                        }
                    }
                }
                if !qty.is_empty() && !value_text.is_empty() {
                    records.push(DividendRow {
                        data: active_date.clone(),
                        ticker,
                        tipo: "D".into(),
                        quantidade: qty,
                        valor: value_text,
                    });
                }
            }
        }
        i += 1;
    }
    sort_rows_by_date(&mut records);
    records
}

/// Ordena pela data de verdade (dd/mm/aaaa); o que não for data fica no fim,
/// como na versão Python.
fn sort_rows_by_date(rows: &mut [DividendRow]) {
    rows.sort_by_cached_key(|row| {
        let date = NaiveDate::parse_from_str(&row.data, "%d/%m/%Y").ok();
        (date.is_none(), date)
    });
}

pub fn sheets_payload(rows: &[DividendRow]) -> serde_json::Value {
    let columns = ["Data", "Ticker", "Tipo", "Quantidade", "Valor Recebido"];
    let mut lines = vec![columns.join("\t")];
    let preview: Vec<serde_json::Value> = rows
        .iter()
        .map(|row| {
            lines.push(format!(
                "{}\t{}\t{}\t{}\t{}",
                row.data, row.ticker, row.tipo, row.quantidade, row.valor
            ));
            serde_json::json!({
                "Data": row.data,
                "Ticker": row.ticker,
                "Tipo": row.tipo,
                "Quantidade": row.quantidade,
                "Valor Recebido": row.valor,
            })
        })
        .collect();
    serde_json::json!({
        "message": format!("Processamento concluído com {} registro(s).", rows.len()),
        "records_extracted": rows.len(),
        "files_received": 1,
        "export_format": "sheets",
        "columns": columns,
        "preview_rows": preview,
        "filename": serde_json::Value::Null,
        "download_url": serde_json::Value::Null,
        "sheets_text": lines.join("\n"),
    })
}
