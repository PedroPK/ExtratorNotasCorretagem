//! Precedência da flag de orquestração: argumento, ambiente, configuração.

use crate::config::Config;
use std::env;

pub fn parse_flag(value: Option<&str>) -> Option<bool> {
    let text = value?.trim().to_ascii_lowercase();
    if text.is_empty() {
        return None;
    }
    match text.as_str() {
        "1" | "true" | "yes" | "on" | "sim" => Some(true),
        "0" | "false" | "no" | "off" | "nao" | "não" => Some(false),
        _ => None,
    }
}

pub fn orchestration_enabled(config: &Config, explicit: Option<bool>) -> bool {
    if let Some(chosen) = explicit {
        return chosen;
    }
    if let Some(chosen) = parse_flag(env::var("EXTRATOR_ORQUESTRATION").ok().as_deref()) {
        return chosen;
    }
    parse_flag(Some(config.get_or("orchestration.enabled", "false"))).unwrap_or(false)
}

pub fn orchestration_workers(config: &Config) -> usize {
    config
        .get_or("orchestration.workers", "2")
        .trim()
        .parse::<usize>()
        .unwrap_or(2)
        .max(1)
}
