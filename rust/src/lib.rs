//! Versão Rust do Extrator de Notas de Corretagem.
//!
//! A implementação Python permanece em `src/`. Este crate lê a mesma
//! configuração em `resouces/` e reproduz extração, exportação, web e métricas.

pub mod config;
pub mod dashboard;
pub mod dedup;
pub mod dividends;
pub mod export;
pub mod extract;
pub mod flags;
pub mod jobs;
pub mod listing;
pub mod mapping_utils;
pub mod model;
pub mod numbers;
pub mod ocr;
pub mod ocr_assets;
pub mod orchestration;
pub mod pages;
pub mod pdf;
pub mod pipeline;
pub mod readers;
pub mod stats;
pub mod ticker;
pub mod web;

pub use config::{project_root, Config};
pub use model::{ExecutionStats, Operation};
