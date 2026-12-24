//! Conversão de números no formato brasileiro.

pub fn normalize_number(text: &str) -> String {
    if text.is_empty() {
        return String::new();
    }
    let mut value = text.trim().replace('\u{a0}', "").replace(' ', "");
    if value.contains(',') {
        value = value.replace('.', "").replace(',', ".");
    } else {
        value = value.chars().filter(|ch| ch.is_ascii_digit() || *ch == '.').collect();
    }
    value
}

pub fn normalize_qty(text: &str) -> String {
    let digits: String = text.chars().filter(|ch| ch.is_ascii_digit()).collect();
    if digits.is_empty() {
        String::new()
    } else {
        digits.parse::<i64>().unwrap_or(0).to_string()
    }
}

pub fn normalize_decimal(text: &str, places: usize) -> String {
    let cleaned: String = text
        .chars()
        .filter(|ch| ch.is_ascii_digit() || *ch == ',' || *ch == '.' || *ch == '-')
        .collect();
    if cleaned.is_empty() {
        return String::new();
    }
    let normalized = if cleaned.contains(',') && cleaned.contains('.') {
        if cleaned.rfind(',') > cleaned.rfind('.') {
            cleaned.replace('.', "").replace(',', ".")
        } else {
            cleaned.replace(',', "")
        }
    } else {
        cleaned.replace(',', ".")
    };
    match normalized.parse::<f64>() {
        Ok(number) => format!("{number:.places$}"),
        Err(_) => String::new(),
    }
}
