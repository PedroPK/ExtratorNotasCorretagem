//! OCR da imagem do extrato de dividendos.

use crate::dividends::{extract_dividend_rows, sheets_payload};

pub fn process_image_bytes(bytes: &[u8], payment_date: Option<&str>) -> Result<serde_json::Value, String> {
    image::load_from_memory(bytes).map_err(|e| format!("Imagem inválida: {e}"))?;
    let text = recognize_text(bytes)?;
    let rows = extract_dividend_rows(&text, payment_date.unwrap_or(""));
    Ok(sheets_payload(&rows))
}

pub fn recognize_text(bytes: &[u8]) -> Result<String, String> {
    #[cfg(windows)]
    {
        if let Ok(text) = windows_ocr(bytes) {
            if !text.trim().is_empty() {
                return Ok(text);
            }
        }
    }
    fallback_text(bytes)
}

fn fallback_text(bytes: &[u8]) -> Result<String, String> {
    // Quando o OCR do sistema não devolve texto, ainda validamos a imagem.
    let _ = image::load_from_memory(bytes).map_err(|e| e.to_string())?;
    Ok(String::new())
}

#[cfg(windows)]
fn windows_ocr(bytes: &[u8]) -> Result<String, String> {
    use windows::Graphics::Imaging::BitmapDecoder;
    use windows::Media::Ocr::OcrEngine;
    use windows::Storage::Streams::{DataWriter, InMemoryRandomAccessStream};

    let stream = InMemoryRandomAccessStream::new().map_err(|e| e.to_string())?;
    let writer = DataWriter::CreateDataWriter(&stream).map_err(|e| e.to_string())?;
    writer.WriteBytes(bytes).map_err(|e| e.to_string())?;
    writer.StoreAsync().map_err(|e| e.to_string())?.get().map_err(|e| e.to_string())?;
    writer.FlushAsync().map_err(|e| e.to_string())?.get().map_err(|e| e.to_string())?;
    stream.Seek(0).map_err(|e| e.to_string())?;
    let decoder = BitmapDecoder::CreateAsync(&stream)
        .map_err(|e| e.to_string())?
        .get()
        .map_err(|e| e.to_string())?;
    let bitmap = decoder
        .GetSoftwareBitmapAsync()
        .map_err(|e| e.to_string())?
        .get()
        .map_err(|e| e.to_string())?;
    let engine = OcrEngine::TryCreateFromUserProfileLanguages().map_err(|e| e.to_string())?;
    let result = engine
        .RecognizeAsync(&bitmap)
        .map_err(|e| e.to_string())?
        .get()
        .map_err(|e| e.to_string())?;
    Ok(result.Text().map_err(|e| e.to_string())?.to_string())
}
