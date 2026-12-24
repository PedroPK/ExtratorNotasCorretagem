//! Utilitários de coleta, geração, sanitização e revisão de mapeamento.

use crate::config::Config;
use crate::listing::{montar_tarefas, read_zip_entry, TaskKind};
use crate::pdf::extract_pages_from_bytes;
use regex::Regex;
use std::collections::{BTreeMap, HashSet};
use std::fs;
use std::path::Path;

pub fn normalize_description(desc: &str) -> String {
    if desc.is_empty() {
        return String::new();
    }
    let mut value = desc.trim().split_whitespace().collect::<Vec<_>>().join(" ");
    value = Regex::new(r"^\s*\d+[\-\s]*").unwrap().replace(&value, "").to_string();
    for pattern in [
        r"(?i)^NB3\s+RV\s+LISTADO\s+C\s+FRACIONARIO\s+",
        r"(?i)^RV\s+LISTADO\s+V\s+VISTA\s+",
        r"(?i)^RV\s+LISTADO\s+V\s+FRACIONARIO\s+",
        r"(?i)^RV\s+LISTADO\s+C\s+FRACIONARIO\s+",
        r"(?i)^C\s+FRACIONARIO\s+",
        r"(?i)^C\s+VISTA\s+",
        r"(?i)^V\s+FRACIONARIO\s+",
        r"(?i)^V\s+VISTA\s+",
        r"(?i)^RV\s+LISTADO\s+",
    ] {
        value = Regex::new(pattern).unwrap().replace(&value, "").to_string();
    }
    value = Regex::new(r"[@#*|]+").unwrap().replace_all(&value, "").to_string();
    value = Regex::new(r"\s+\d+[\d\s,.\-/]*[A-Za-z]?$").unwrap().replace(&value, "").to_string();
    value.trim_matches(|ch: char| ch.is_whitespace() || "-.,;:()".contains(ch)).split_whitespace().collect::<Vec<_>>().join(" ")
}

pub fn collect_descriptions(input_path: Option<&str>, year: Option<i32>) -> Result<Vec<String>, String> {
    let config = Config::load();
    let path = input_path
        .map(|value| config.resolve_path(value))
        .unwrap_or_else(|| config.input_folder());
    if !path.exists() {
        return Err(format!("Caminho não encontrado: {}", path.display()));
    }
    let batch = montar_tarefas(&path, year, "name");
    let mut descriptions = HashSet::new();
    let password = config.pdf_password();
    let pattern = Regex::new(r"(?i)([A-Za-zÀ-ÿ0-9.\- ]{2,60}?)\s+(ON|PN|PNA|PNB|DR)\b(?:\s+NM|\s+N1|\s+N2)?").unwrap();
    for task in batch.tasks {
        let bytes = match task.kind {
            TaskKind::File { path } => fs::read(path).unwrap_or_default(),
            TaskKind::ZipEntry { zip, name } => read_zip_entry(&zip, &name).unwrap_or_default(),
        };
        if bytes.is_empty() {
            continue;
        }
        if let Ok(pages) = extract_pages_from_bytes(&bytes, password.as_deref()) {
            for page in pages {
                for caps in pattern.captures_iter(&page.text) {
                    descriptions.insert(normalize_description(caps.get(0).unwrap().as_str()));
                }
            }
        }
    }
    let mut items: Vec<String> = descriptions.into_iter().filter(|item| !item.is_empty()).collect();
    items.sort();
    Ok(items)
}

pub fn generate_ticker_heuristic(description: &str) -> Option<String> {
    let parsed = parse_asset_name(description);
    let especiais = [
        ("EMBRAER", "EMBR", 3),
        ("SUZANO", "SUZB", 3),
        ("PETROBRAS", "PETR", 3),
        ("VALE", "VALE", 3),
        ("PORTO", "PSSA", 3),
    ];
    let upper = parsed.0.to_uppercase();
    for (name, prefix, suffix) in especiais {
        if upper.starts_with(name) {
            return Some(format!("{prefix}{suffix}"));
        }
    }
    let suffix = parsed.2?;
    let letters: String = upper.chars().filter(|ch| ch.is_ascii_alphabetic()).take(4).collect();
    let prefix = format!("{letters:X<4}");
    Some(format!("{prefix}{suffix}"))
}

fn parse_asset_name(asset_name: &str) -> (String, String, Option<i32>) {
    let re = Regex::new(r"(?i)([A-Za-zÀ-ÿ0-9.\- ]{2,80}?)\s+(ON|PN|PNA|PNB|DR)\b").unwrap();
    if let Some(caps) = re.captures(asset_name) {
        let empresa = caps.get(1).unwrap().as_str().trim().to_string();
        let tipo = caps.get(2).unwrap().as_str().to_uppercase();
        let suffix = match tipo.as_str() {
            "ON" => Some(3),
            "PN" => Some(4),
            "PNA" => Some(5),
            "PNB" => Some(6),
            _ => None,
        };
        return (empresa, tipo, suffix);
    }
    (asset_name.to_string(), "ON".into(), Some(3))
}

pub fn generate_mapping(from_pdf: bool, year: Option<i32>) -> Result<(), String> {
    let config = Config::load();
    let mapping_path = config.project_root().join("resouces").join("tickerMapping.properties");
    let mut mapping = config.ticker_mapping();
    let descriptions = if from_pdf {
        collect_descriptions(None, year)?
    } else {
        mapping.keys().cloned().collect()
    };
    for desc in descriptions {
        mapping.entry(desc.clone()).or_insert_with(|| generate_ticker_heuristic(&desc).unwrap_or_default());
    }
    write_mapping(&mapping_path, &mapping)?;
    Ok(())
}

fn write_mapping(path: &Path, mapping: &std::collections::HashMap<String, String>) -> Result<(), String> {
    let mut ordered: BTreeMap<_, _> = mapping.iter().collect();
    let mut content = String::from("# Mapeamento de Descrições de Ativos para Tickers B3\n");
    for (desc, ticker) in ordered.iter_mut() {
        content.push_str(&format!("{desc}={ticker}\n"));
    }
    fs::write(path, content).map_err(|e| e.to_string())
}

pub fn validate_mapping(desc: &str, ticker: &str) -> (bool, String) {
    let desc_upper = desc.to_uppercase();
    let ticker_upper = ticker.to_uppercase();
    if ticker_upper.starts_with("0P") {
        return (true, "ISIN/Código Especial".into());
    }
    if ticker_upper.ends_with("11") {
        return (true, "Fundo/Classes Especiais".into());
    }
    if desc_upper.ends_with(" ON") && !ticker_upper.ends_with('3') {
        return (false, format!("ON deve terminar em 3 (não em {})", ticker.chars().last().unwrap_or('?')));
    }
    if desc_upper.ends_with(" PN") {
        let last = ticker_upper.chars().last().unwrap_or('?');
        if !['4', '5', '6'].contains(&last) {
            return (false, format!("PN deve terminar em 4/5/6 (não em {last})"));
        }
    }
    (true, "OK".into())
}

pub fn sanitize_mappings(fix: bool, report: bool) {
    let config = Config::load();
    let mapping = config.ticker_mapping();
    let mut issues = 0;
    for (desc, ticker) in &mapping {
        let (ok, message) = validate_mapping(desc, ticker);
        if !ok {
            issues += 1;
            println!("{desc} -> {ticker} ({message})");
            if fix {
                if let Some(corrected) = generate_ticker_heuristic(desc) {
                    println!("  corrigido para {corrected}");
                }
            }
        }
    }
    println!("Problemas encontrados: {issues}");
    if report {
        let path = config.output_folder().join("sanitize_tickers_report.csv");
        let _ = fs::create_dir_all(config.output_folder());
        let _ = fs::write(path, format!("issues,{issues}\n"));
    }
}

pub fn review_unmapped() {
    let config = Config::load();
    let unmapped_path = config.project_root().join("resouces").join("tickerMapping_unmapped.properties");
    let mapping_path = config.project_root().join("resouces").join("tickerMapping.properties");
    if !unmapped_path.is_file() {
        println!("Arquivo não encontrado: {}", unmapped_path.display());
        return;
    }
    let mut mapping = config.ticker_mapping();
    let Ok(content) = fs::read_to_string(&unmapped_path) else {
        return;
    };
    let mut imported = 0;
    let mut remaining = Vec::new();
    for line in content.lines() {
        if line.trim().is_empty() || line.trim().starts_with('#') {
            remaining.push(line.to_string());
            continue;
        }
        if let Some((desc, ticker)) = line.split_once('=') {
            let desc = desc.trim();
            let ticker = ticker.trim();
            if ticker.is_empty() {
                remaining.push(line.to_string());
            } else if mapping.contains_key(desc) {
                remaining.push(line.to_string());
            } else {
                mapping.insert(desc.to_string(), ticker.to_string());
                imported += 1;
            }
        } else {
            remaining.push(line.to_string());
        }
    }
    if imported > 0 {
        let _ = write_mapping(&mapping_path, &mapping);
        let _ = fs::write(unmapped_path, remaining.join("\n"));
    }
    println!("Mapeamentos importados: {imported}");
}
