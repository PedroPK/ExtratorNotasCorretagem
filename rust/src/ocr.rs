//! OCR da imagem do extrato de dividendos.
//!
//! No Windows usa o leitor do sistema. No Mac e no Linux usa os mesmos modelos
//! do RapidOCR da versão Python, preparados por `preparar_ocr`. Uma leitura que
//! não pode ser feita vira erro com o motivo, nunca um texto vazio.

use crate::dividends::{extract_dividend_rows, sheets_payload};

pub fn process_image_bytes(
    bytes: &[u8],
    payment_date: Option<&str>,
) -> Result<serde_json::Value, String> {
    let text = recognize_text(bytes)?;
    let rows = extract_dividend_rows(&text, payment_date.unwrap_or(""));
    Ok(sheets_payload(&rows))
}

/// Texto da imagem, uma linha por trecho lido. Só uma leitura bem-sucedida
/// devolve texto, que pode ser vazio.
pub fn recognize_text(bytes: &[u8]) -> Result<String, String> {
    let image = image::load_from_memory(bytes).map_err(|e| format!("Imagem inválida: {e}"))?;
    platform::read(bytes, image).map_err(|reason| format!("Falha no OCR da imagem: {reason}"))
}

#[cfg(not(windows))]
mod platform {
    use std::panic::{catch_unwind, AssertUnwindSafe};
    use std::path::{Path, PathBuf};
    use std::sync::Mutex;

    use image::{DynamicImage, RgbImage};
    use rapidocr_core::{config::RapidOcrConfig, OcrRuntime, RapidOcr};

    use crate::ocr_assets::{assets_dir, current_manifest, verify};

    /// Motor carregado e a pasta de onde veio. Só volta para cá depois de uma
    /// leitura bem-sucedida: falha de carga, erro ou pânico não ficam guardados.
    static ENGINE: Mutex<Option<(PathBuf, RapidOcr)>> = Mutex::new(None);

    pub(super) fn read(_bytes: &[u8], image: DynamicImage) -> Result<String, String> {
        // Como o `convert("RGB")` do Python: a transparência é descartada.
        let image = image.to_rgb8();
        let dir = assets_dir();
        let mut cached = ENGINE
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let loaded = cached.take().filter(|(from, _)| *from == dir);

        let (engine, text) = catch_unwind(AssertUnwindSafe(|| {
            let mut engine = match loaded {
                Some((_, engine)) => engine,
                None => load(&dir)?,
            };
            let text = run(&mut engine, &image)?;
            Ok::<_, String>((engine, text))
        }))
        .map_err(|_| "o motor de leitura parou de forma inesperada.".to_string())??;

        *cached = Some((dir, engine));
        Ok(text)
    }

    fn load(dir: &Path) -> Result<RapidOcr, String> {
        let library = verify(dir, &current_manifest()?)?;
        // Caminho absoluto da pasta preparada, nunca a biblioteca do sistema.
        let runtime = OcrRuntime::load_from(&library).map_err(|e| format!("{e:#}"))?;
        RapidOcr::new_with_runtime(RapidOcrConfig::ppocr_v6_small(dir), &runtime)
            .map_err(|e| format!("{e:#}"))
    }

    fn run(engine: &mut RapidOcr, image: &RgbImage) -> Result<String, String> {
        let output = engine.run_image(image).map_err(|e| format!("{e:#}"))?;
        let mut lines: Vec<(f32, f32, String)> = output
            .lines
            .into_iter()
            .map(|line| {
                let points = line.bbox.points;
                let least = |axis: usize| {
                    points
                        .iter()
                        .map(|point| point[axis])
                        .fold(f32::INFINITY, f32::min)
                };
                (least(1), least(0), line.text.trim().to_string())
            })
            .filter(|(_, _, text)| !text.is_empty())
            .collect();
        // A ordem do Python: de cima para baixo e da esquerda para a direita.
        lines.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
        Ok(lines
            .into_iter()
            .map(|(_, _, text)| text)
            .collect::<Vec<_>>()
            .join("\n"))
    }
}

#[cfg(windows)]
mod platform {
    use image::DynamicImage;
    use windows::Graphics::Imaging::BitmapDecoder;
    use windows::Media::Ocr::OcrEngine;
    use windows::Storage::Streams::{DataWriter, InMemoryRandomAccessStream};

    pub(super) fn read(bytes: &[u8], _image: DynamicImage) -> Result<String, String> {
        let stream = InMemoryRandomAccessStream::new().map_err(|e| e.to_string())?;
        let writer = DataWriter::CreateDataWriter(&stream).map_err(|e| e.to_string())?;
        writer.WriteBytes(bytes).map_err(|e| e.to_string())?;
        writer
            .StoreAsync()
            .map_err(|e| e.to_string())?
            .get()
            .map_err(|e| e.to_string())?;
        writer
            .FlushAsync()
            .map_err(|e| e.to_string())?
            .get()
            .map_err(|e| e.to_string())?;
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
}
