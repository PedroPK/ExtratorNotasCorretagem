//! Prepara a leitura de imagem no Mac e no Linux: baixa e confere os modelos e o
//! ONNX Runtime. Rodar uma vez; repetir não baixa o que já está certo.

use std::io::Write;
use std::process::ExitCode;
use std::time::Duration;

use extrator_notas_corretagem::ocr_assets::{assets_dir, current_manifest, prepare};

fn main() -> ExitCode {
    if cfg!(windows) {
        println!("O Windows usa o leitor de imagem do próprio sistema: não há o que preparar.");
        return ExitCode::SUCCESS;
    }
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("Erro: {error}");
            ExitCode::FAILURE
        }
    }
}

fn run() -> Result<(), String> {
    let manifest = current_manifest()?;
    let dir = assets_dir();
    // Sem identificação, o modelscope.cn responde 403.
    let client = reqwest::blocking::Client::builder()
        .user_agent(concat!("extrator-notas/", env!("CARGO_PKG_VERSION")))
        .connect_timeout(Duration::from_secs(30))
        .timeout(Duration::from_secs(15 * 60))
        .build()
        .map_err(|e| e.to_string())?;
    let fetch = |url: &str, output: &mut dyn Write| -> Result<(), String> {
        println!("Baixando {url}");
        let mut response = client
            .get(url)
            .send()
            .and_then(|response| response.error_for_status())
            .map_err(|e| e.to_string())?;
        response.copy_to(output).map_err(|e| e.to_string())?;
        Ok(())
    };

    println!("Pasta da leitura de imagem: {}", dir.display());
    let written = prepare(&dir, &manifest, &fetch)?;
    if written.is_empty() {
        println!("Tudo já estava preparado.");
    } else {
        println!("Preparado: {}", written.join(", "));
    }
    Ok(())
}
