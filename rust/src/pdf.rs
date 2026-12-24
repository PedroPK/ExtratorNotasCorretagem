//! Abertura de PDF, inclusive protegido por senha, e extração de texto por página.

use lopdf::Document;
use std::path::Path;

#[derive(Debug, Clone)]
pub struct PdfPageText {
    pub page_number: i32,
    pub text: String,
}

pub fn extract_pages_from_path(path: &Path, password: Option<&str>) -> Result<Vec<PdfPageText>, String> {
    let bytes = std::fs::read(path).map_err(|e| e.to_string())?;
    extract_pages_from_bytes(&bytes, password)
}

pub fn extract_pages_from_bytes(bytes: &[u8], password: Option<&str>) -> Result<Vec<PdfPageText>, String> {
    let decrypted = decrypt_if_needed(bytes, password)?;
    match pdf_extract::extract_text_from_mem_by_pages(&decrypted) {
        Ok(pages) => Ok(pages
            .into_iter()
            .enumerate()
            .map(|(index, text)| PdfPageText {
                page_number: (index as i32) + 1,
                text,
            })
            .collect()),
        Err(_) => extract_with_lopdf(&decrypted),
    }
}

fn decrypt_if_needed(bytes: &[u8], password: Option<&str>) -> Result<Vec<u8>, String> {
    let mut doc = Document::load_mem(bytes).map_err(|e| e.to_string())?;
    if doc.is_encrypted() {
        let pwd = password.unwrap_or("");
        doc.decrypt(pwd).map_err(|e| format!("PDF protegido: {e}"))?;
        let mut out = Vec::new();
        doc.save_to(&mut out).map_err(|e| e.to_string())?;
        return Ok(out);
    }
    Ok(bytes.to_vec())
}

fn extract_with_lopdf(bytes: &[u8]) -> Result<Vec<PdfPageText>, String> {
    let doc = Document::load_mem(bytes).map_err(|e| e.to_string())?;
    let mut pages = Vec::new();
    for (index, page_id) in doc.get_pages() {
        let text = doc.extract_text(&[page_id.0]).unwrap_or_default();
        pages.push(PdfPageText {
            page_number: index as i32,
            text,
        });
    }
    Ok(pages)
}
