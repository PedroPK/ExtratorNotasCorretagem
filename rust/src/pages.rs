//! Páginas HTML da web de notas e do dashboard.
//!
//! O layout, o CSS e o JavaScript são os mesmos da aplicação Python.
//! Os arquivos em `rust/assets/` foram extraídos de `src/webapp.py` e
//! `src/stats_webapp.py`, com `data-testid` nos controles interativos.

use crate::config::Config;
use crate::flags::orchestration_enabled;
use chrono::Local;
use std::sync::OnceLock;

const NOTES_HTML: &str = include_str!("../assets/notes.html");
const DASHBOARD_HTML: &str = include_str!("../assets/dashboard.html");

fn server_started_label() -> &'static str {
    static STARTED: OnceLock<String> = OnceLock::new();
    STARTED.get_or_init(|| Local::now().format("%d/%m/%Y %H:%M:%S").to_string())
}

pub fn notes_page(config: &Config) -> String {
    let checked = if orchestration_enabled(config, None) {
        "checked"
    } else {
        ""
    };
    NOTES_HTML
        .replace("__SERVER_STARTED_AT__", server_started_label())
        .replace("__ORCHESTRATION_CHECKED__", checked)
}

pub fn dashboard_page() -> String {
    DASHBOARD_HTML.to_string()
}
