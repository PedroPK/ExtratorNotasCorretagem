//! Leitura real das imagens de exemplo no Mac e no Linux. Exige a preparação:
//! `cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr`.
#![cfg(not(windows))]

use std::fs;
use std::io::Cursor;
use std::os::unix::fs::symlink;
use std::path::Path;
use std::sync::{Mutex, MutexGuard};

use extrator_notas_corretagem::ocr::process_image_bytes;
use extrator_notas_corretagem::ocr_assets::{
    assets_dir, current_manifest, DIR_VARIABLE, PREPARE_COMMAND,
};
use extrator_notas_corretagem::project_root;

/// Resultado do Python (`sheets_text`) para `image 01.png`.
const IMAGE_01: &str = "Data\tTicker\tTipo\tQuantidade\tValor Recebido\n\
    08/06/2026\tRZTR11\tD\t230\t230,00\n\
    08/06/2026\tPORD11\tD\t2575\t252,35\n\
    08/06/2026\tPLAG11\tD\t245\t159,25\n\
    08/06/2026\tHSAF11\tD\t240\t228,00\n\
    12/06/2026\tKNCR11\tD\t260\t286,00";

/// O mesmo para `image 02.png`, que diz "Hoje" no lugar da data.
const IMAGE_02: &str = "Data\tTicker\tTipo\tQuantidade\tValor Recebido\n\
    {hoje}\tTVRI11\tD\t245\t257,25\n\
    {hoje}\tMXRF11\tD\t1950\t195,00\n\
    {hoje}\tFLCR11\tD\t255\t293,25\n\
    {hoje}\tBTCI11\tD\t1925\t202,12";

/// A pasta dos arquivos vem de uma variável do processo: um teste por vez.
fn exclusive() -> MutexGuard<'static, ()> {
    static LOCK: Mutex<()> = Mutex::new(());
    LOCK.lock().unwrap_or_else(|poisoned| poisoned.into_inner())
}

fn sample(name: &str) -> Vec<u8> {
    let path = project_root()
        .join("resouces/inputNotasCorretagem/img")
        .join(name);
    fs::read(path).unwrap()
}

fn read_with_dir(dir: &Path, bytes: &[u8]) -> Result<serde_json::Value, String> {
    std::env::set_var(DIR_VARIABLE, dir);
    let result = process_image_bytes(bytes, None);
    std::env::remove_var(DIR_VARIABLE);
    result
}

/// Liga os arquivos preparados a outra pasta, menos o que for pedido. O atalho
/// mantém o mesmo caminho real da biblioteca do ONNX Runtime.
fn link_assets(into: &Path, except: &str) {
    let manifest = current_manifest().unwrap();
    let prepared = assets_dir();
    let names = manifest
        .models
        .iter()
        .map(|model| &model.filename)
        .chain([&manifest.dictionary, &manifest.runtime.library]);
    for name in names.filter(|name| *name != except) {
        assert!(
            prepared.join(name).is_file(),
            "leitura não preparada; rode: {PREPARE_COMMAND}"
        );
        symlink(prepared.join(name), into.join(name)).unwrap();
    }
}

fn assert_rows(image: &str, expected: &str) {
    let result = process_image_bytes(&sample(image), None).unwrap();
    assert_eq!(result["sheets_text"], expected);
    assert_eq!(
        result["records_extracted"],
        expected.lines().count() as u64 - 1
    );
}

#[test]
fn image_01_gives_the_same_entries_as_python() {
    let _guard = exclusive();
    assert_rows("image 01.png", IMAGE_01);
}

#[test]
fn image_02_gives_the_same_entries_as_python() {
    let _guard = exclusive();
    let today = chrono::Local::now().format("%d/%m/%Y").to_string();
    assert_rows("image 02.png", &IMAGE_02.replace("{hoje}", &today));
}

#[test]
fn missing_files_say_what_to_run_and_preparing_needs_no_restart() {
    let _guard = exclusive();
    let dir = tempfile::tempdir().unwrap();
    let image = sample("image 01.png");

    let error = read_with_dir(dir.path(), &image).unwrap_err();
    assert!(error.starts_with("Falha no OCR da imagem"), "{error}");
    assert!(error.contains(PREPARE_COMMAND), "{error}");
    assert!(error.contains(&dir.path().display().to_string()), "{error}");

    link_assets(dir.path(), "");
    let result = read_with_dir(dir.path(), &image).unwrap();
    assert_eq!(result["records_extracted"], 5);
}

#[test]
fn tampered_file_is_an_error_and_not_an_empty_result() {
    let _guard = exclusive();
    let dir = tempfile::tempdir().unwrap();
    let dictionary = current_manifest().unwrap().dictionary;
    link_assets(dir.path(), &dictionary);
    fs::write(dir.path().join(&dictionary), "a\n").unwrap();

    let error = read_with_dir(dir.path(), &sample("image 01.png")).unwrap_err();

    assert!(error.contains(&dictionary), "{error}");
    assert!(error.contains("não confere"), "{error}");
}

#[test]
fn invalid_image_is_reported_as_such() {
    let _guard = exclusive();
    let error = process_image_bytes(b"isto nao e uma imagem", None).unwrap_err();
    assert!(error.starts_with("Imagem inválida"), "{error}");
}

#[test]
fn image_without_entries_is_a_success_with_zero_records() {
    let _guard = exclusive();
    let blank = image::RgbImage::from_pixel(400, 200, image::Rgb([255, 255, 255]));
    let mut png = Cursor::new(Vec::new());
    blank.write_to(&mut png, image::ImageFormat::Png).unwrap();

    let result = process_image_bytes(png.get_ref(), None).unwrap();

    assert_eq!(result["records_extracted"], 0);
}
