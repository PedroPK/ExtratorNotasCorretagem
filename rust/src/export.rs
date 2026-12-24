//! Exportação CSV, XLSX (abas Dados e Árvore) e JSON.

use crate::config::Config;
use crate::dedup::sort_by_date;
use crate::model::Operation;
use crate::ticker::normalize_ticker;
use chrono::Local;
use rust_xlsxwriter::{Workbook, Worksheet};
use std::fs;
use std::path::PathBuf;

pub fn export_operations(
    config: &Config,
    operations: &[Operation],
    format: Option<&str>,
    ticker: Option<&str>,
) -> Result<PathBuf, String> {
    if operations.is_empty() {
        return Err("Nenhum dado para exportar".into());
    }
    let mut rows = operations.to_vec();
    sort_by_date(&mut rows);
    let format = format
        .map(|value| value.to_ascii_lowercase())
        .unwrap_or_else(|| config.output_format());
    let folder = config.output_folder();
    fs::create_dir_all(&folder).map_err(|e| e.to_string())?;
    let timestamp = Local::now().format("%Y%m%d_%H%M%S");
    let suffix = ticker
        .filter(|value| !value.is_empty())
        .map(|value| format!("_{}", normalize_ticker(value)))
        .unwrap_or_default();

    match format.as_str() {
        "csv" => {
            let path = folder.join(format!("dados_extraidos{suffix}_{timestamp}.csv"));
            write_csv(&path, &rows)?;
            Ok(path)
        }
        "json" => {
            let path = folder.join(format!("dados_extraidos{suffix}_{timestamp}.json"));
            let payload: Vec<serde_json::Value> = rows
                .iter()
                .map(|op| {
                    serde_json::json!({
                        "Data": op.data,
                        "Ticker": op.ticker,
                        "Operação": op.operacao,
                        "Quantidade": op.quantidade,
                        "Preço": op.preco,
                    })
                })
                .collect();
            fs::write(&path, serde_json::to_string_pretty(&payload).unwrap()).map_err(|e| e.to_string())?;
            Ok(path)
        }
        "xlsx" => {
            let path = folder.join(format!("dados_extraidos{suffix}_{timestamp}.xlsx"));
            write_xlsx(&path, &rows)?;
            Ok(path)
        }
        other => Err(format!("Formato não suportado: {other}")),
    }
}

fn write_csv(path: &PathBuf, rows: &[Operation]) -> Result<(), String> {
    let mut writer = csv::WriterBuilder::new().from_path(path).map_err(|e| e.to_string())?;
    writer
        .write_record(["Data", "Ticker", "Operação", "Quantidade", "Preço"])
        .map_err(|e| e.to_string())?;
    for op in rows {
        writer
            .write_record([&op.data, &op.ticker, &op.operacao, &op.quantidade, &op.preco])
            .map_err(|e| e.to_string())?;
    }
    writer.flush().map_err(|e| e.to_string())?;
    let content = fs::read(path).map_err(|e| e.to_string())?;
    let mut with_bom = vec![0xEF, 0xBB, 0xBF];
    with_bom.extend(content);
    fs::write(path, with_bom).map_err(|e| e.to_string())?;
    Ok(())
}

fn write_xlsx(path: &PathBuf, rows: &[Operation]) -> Result<(), String> {
    let mut workbook = Workbook::new();
    {
        let sheet = workbook.add_worksheet();
        sheet.set_name("Dados").map_err(|e| e.to_string())?;
        write_header(sheet, &["Data", "Ticker", "Operação", "Quantidade", "Preço"])?;
        for (index, op) in rows.iter().enumerate() {
            let row = (index + 1) as u32;
            sheet.write_string(row, 0, &op.data).map_err(|e| e.to_string())?;
            sheet.write_string(row, 1, &op.ticker).map_err(|e| e.to_string())?;
            sheet.write_string(row, 2, &op.operacao).map_err(|e| e.to_string())?;
            sheet.write_string(row, 3, &op.quantidade).map_err(|e| e.to_string())?;
            sheet
                .write_string(row, 4, &op.preco.replace('.', ","))
                .map_err(|e| e.to_string())?;
        }
    }
    {
        let sheet = workbook.add_worksheet();
        sheet.set_name("Árvore").map_err(|e| e.to_string())?;
        write_header(sheet, &["Ano", "Mes", "Dia", "Data", "Ticker", "Operação", "Quantidade", "Preço"])?;
        let tree = tree_rows(rows);
        for (index, row) in tree.iter().enumerate() {
            let excel_row = (index + 1) as u32;
            for (col, value) in row.iter().enumerate() {
                sheet
                    .write_string(excel_row, col as u16, value)
                    .map_err(|e| e.to_string())?;
            }
        }
    }
    workbook.save(path).map_err(|e| e.to_string())?;
    Ok(())
}

fn write_header(sheet: &mut Worksheet, headers: &[&str]) -> Result<(), String> {
    for (index, header) in headers.iter().enumerate() {
        sheet
            .write_string(0, index as u16, *header)
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

pub fn tree_rows(rows: &[Operation]) -> Vec<[String; 8]> {
    let mut result = Vec::new();
    let mut prev = String::new();
    for op in rows {
        let parts: Vec<&str> = op.data.split('/').collect();
        let (day, month, year) = if parts.len() == 3 {
            (parts[0].to_string(), parts[1].to_string(), parts[2].to_string())
        } else {
            (String::new(), String::new(), String::new())
        };
        let period = format!("{year}-{month}-{day}");
        let show_year = if prev.is_empty() || !prev.starts_with(&year) { year.clone() } else { String::new() };
        let year_month = format!("{year}-{month}");
        let prev_year_month = if prev.len() >= 7 { prev[..7].to_string() } else { String::new() };
        let show_month = if prev.is_empty() || year_month != prev_year_month { month.clone() } else { String::new() };
        let show_day = if prev.is_empty() || period != prev { day.clone() } else { String::new() };
        result.push([
            show_year,
            show_month,
            show_day,
            op.data.clone(),
            op.ticker.clone(),
            op.operacao.clone(),
            op.quantidade.clone(),
            op.preco.replace('.', ","),
        ]);
        prev = period;
    }
    result
}
