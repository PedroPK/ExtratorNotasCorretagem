//! Resolução de ticker: regex B3, mapeamento, dicionário interno e fuzzy.

use regex::Regex;
use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

fn ticker_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"[A-Z]{4}\d{2}").unwrap())
}

pub fn de_para_tickers() -> HashMap<String, String> {
    HashMap::from([
        ("PORTOSEGURO".into(), "PSSA3".into()),
        ("PETROBRAS".into(), "PETR3".into()),
        ("COPEL ON ED N1".into(), "CPLE3".into()),
        ("NEOENERGIA ON NM".into(), "NEOE3".into()),
        ("VALE ON".into(), "VALE3".into()),
    ])
}

pub fn normalize_ticker(value: &str) -> String {
    value.chars().filter(|ch| !ch.is_whitespace()).collect::<String>().to_uppercase()
}

pub fn normalize_text_for_comparison(text: &str) -> String {
    let mut value = text.to_uppercase();
    value = value.replace('-', " ");
    value = value
        .chars()
        .map(|ch| if ch.is_ascii_alphanumeric() || ch.is_whitespace() { ch } else { ' ' })
        .collect();
    value.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn significant_words(text: &str) -> HashSet<String> {
    let stop: HashSet<&str> = ["ON", "PN", "NM", "N1", "N2", "ED", "EDUC", "PREFER", "ORDINARIA"]
        .into_iter()
        .collect();
    let words: HashSet<String> = normalize_text_for_comparison(text)
        .split_whitespace()
        .map(str::to_string)
        .collect();
    let significant: HashSet<String> = words.difference(&stop.iter().map(|s| s.to_string()).collect()).cloned().collect();
    if significant.is_empty() {
        words
    } else {
        significant
    }
}

fn fuzzy_match(cell: &str, mapping_name: &str) -> bool {
    let cell_words = significant_words(cell);
    let mapping_words = significant_words(mapping_name);
    if mapping_words.is_empty() {
        return false;
    }
    let common = cell_words.intersection(&mapping_words).count();
    let percentage = common as f64 / mapping_words.len() as f64;
    percentage >= 0.70 || common >= 2
}

fn fuzzy_score(cell: &str, mapping_name: &str) -> f64 {
    let cell_words = significant_words(cell);
    let mapping_words = significant_words(mapping_name);
    if mapping_words.is_empty() {
        return 0.0;
    }
    let common = cell_words.intersection(&mapping_words).count() as f64;
    let base = common / mapping_words.len() as f64;
    let specificity = mapping_words.len() as f64 / (cell_words.len() + mapping_words.len()) as f64;
    0.9 * base + 0.1 * specificity
}

fn sequence_ratio(a: &str, b: &str) -> f64 {
    let left = normalize_text_for_comparison(a);
    let right = normalize_text_for_comparison(b);
    if left.is_empty() || right.is_empty() {
        return 0.0;
    }
    let matches = lcs_len(&left, &right) as f64;
    2.0 * matches / (left.chars().count() + right.chars().count()) as f64
}

fn lcs_len(a: &str, b: &str) -> usize {
    let a: Vec<char> = a.chars().collect();
    let b: Vec<char> = b.chars().collect();
    let mut prev = vec![0; b.len() + 1];
    let mut curr = vec![0; b.len() + 1];
    for i in 1..=a.len() {
        for j in 1..=b.len() {
            curr[j] = if a[i - 1] == b[j - 1] {
                prev[j - 1] + 1
            } else {
                prev[j].max(curr[j - 1])
            };
        }
        std::mem::swap(&mut prev, &mut curr);
        curr.fill(0);
    }
    prev[b.len()]
}

fn best_fuzzy(cell: &str, mapping: &HashMap<String, String>) -> Option<String> {
    let mut best: Option<(f64, String)> = None;
    for (name, ticker) in mapping {
        if fuzzy_match(cell, name) {
            let score = fuzzy_score(cell, name);
            if best.as_ref().map(|(current, _)| score > *current).unwrap_or(true) {
                best = Some((score, ticker.clone()));
            }
        }
    }
    best.map(|(_, ticker)| ticker)
}

/// Extrai o ticker de uma célula ou lista de células.
pub fn extract_ticker_from_cells(cells: &[String], mapping: &HashMap<String, String>) -> Option<String> {
    let de_para = de_para_tickers();
    for cell in cells {
        let cell_str = cell.trim();
        if cell_str.is_empty() {
            continue;
        }
        if let Some(found) = ticker_re().find(&cell_str.to_uppercase()) {
            return Some(found.as_str().to_string());
        }
        let normalized = normalize_text_for_comparison(cell_str);
        for (name, ticker) in mapping {
            if normalize_text_for_comparison(name) == normalized {
                return Some(ticker.clone());
            }
        }
        if let Some(ticker) = best_fuzzy(cell_str, mapping) {
            return Some(ticker);
        }
        for (name, ticker) in &de_para {
            if normalize_text_for_comparison(name) == normalized {
                return Some(ticker.clone());
            }
        }
        if let Some(ticker) = best_fuzzy(cell_str, &de_para) {
            return Some(ticker);
        }
        for (name, ticker) in mapping {
            if sequence_ratio(cell_str, name) >= 0.85 {
                return Some(ticker.clone());
            }
        }
        for (name, ticker) in &de_para {
            if sequence_ratio(cell_str, name) >= 0.85 {
                return Some(ticker.clone());
            }
        }
    }
    None
}
