//! Modelo de operação exportável e JSON de execução.

use serde::{Deserialize, Serialize};

/// Operação de nota: Data, Ticker, Operação, Quantidade e Preço.
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Operation {
    #[serde(rename = "Data")]
    pub data: String,
    #[serde(rename = "Ticker")]
    pub ticker: String,
    #[serde(rename = "Operação")]
    pub operacao: String,
    #[serde(rename = "Quantidade")]
    pub quantidade: String,
    #[serde(rename = "Preço")]
    pub preco: String,
    #[serde(skip)]
    pub origem: String,
    #[serde(skip)]
    pub arquivo: String,
    #[serde(skip)]
    pub pagina: Option<i32>,
}

impl Operation {
    pub fn exportable(&self) -> Self {
        Self {
            data: self.data.clone(),
            ticker: self.ticker.clone(),
            operacao: self.operacao.clone(),
            quantidade: self.quantidade.clone(),
            preco: self.preco.clone(),
            origem: String::new(),
            arquivo: String::new(),
            pagina: None,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct ExecutionTotals {
    pub estimated_pdfs: i64,
    pub processed_files: i64,
    pub failed_files: i64,
    pub ignored_files: i64,
    pub pages_processed: i64,
    pub records_extracted: i64,
    pub records_discarded_overlap: i64,
    pub elapsed_seconds: f64,
    pub avg_seconds_per_pdf: f64,
    pub avg_seconds_per_page: f64,
    pub avg_records_per_pdf: f64,
    pub avg_seconds_per_record: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FileMetrics {
    pub file_name: String,
    pub status: String,
    pub page_count: i64,
    pub records_extracted: i64,
    pub elapsed_seconds: f64,
    pub avg_seconds_per_page: f64,
    pub avg_seconds_per_record: f64,
    pub pages: Vec<serde_json::Value>,
    pub error: Option<String>,
}

/// JSON de execução comparável entre Python e Rust.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutionStats {
    pub execution_id: String,
    pub started_at: String,
    pub finished_at: Option<String>,
    pub input_path: String,
    pub year_filter: Option<i32>,
    pub sort_by: String,
    pub status: String,
    pub execution_mode: String,
    pub worker_count: Option<i64>,
    pub implementation: String,
    pub totals: ExecutionTotals,
    pub files: Vec<FileMetrics>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
}
