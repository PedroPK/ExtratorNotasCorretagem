//! Arquivos usados pela leitura de imagem no Mac e no Linux: modelos do
//! RapidOCR, dicionário e ONNX Runtime.
//!
//! O comando `preparar_ocr` os baixa uma vez, de origens oficiais, e só põe no
//! lugar o que confere com o SHA-256 guardado aqui. A leitura confere os mesmos
//! hashes antes de carregar o motor.

use std::fs::{self, File};
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};

use sha2::{Digest, Sha256};

/// Variável de ambiente que troca a pasta dos arquivos.
pub const DIR_VARIABLE: &str = "EXTRATOR_OCR_DIR";

/// Comando que a pessoa roda para preparar a leitura.
pub const PREPARE_COMMAND: &str = "cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr";

const DICTIONARY_FILE: &str = "ppocrv6_dict.txt";
const DICTIONARY_SHA256: &str = "b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d";
const RECOGNITION_FILE: &str = "PP-OCRv6_rec_small.onnx";

// Endereços e hashes publicados pelo pacote Python `rapidocr` (default_models.yaml).
const MODELS: [(&str, &str, &str); 3] = [
    (
        "PP-OCRv6_det_small.onnx",
        "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/det/PP-OCRv6_det_small.onnx",
        "090f04abcd9d9a7498bc4ebf677e4cb9bdce1fe4197ddb7e529f1ef44e1ff94f",
    ),
    (
        RECOGNITION_FILE,
        "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/rec/PP-OCRv6_rec_small.onnx",
        "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884",
    ),
    (
        "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv4/cls/ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        "e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c",
    ),
];

const RUNTIME_RELEASE: &str = "https://github.com/microsoft/onnxruntime/releases/download/v1.23.2";

/// Um arquivo baixado como está.
#[derive(Debug, Clone)]
pub struct Download {
    pub filename: String,
    pub url: String,
    pub sha256: String,
}

/// O pacote do ONNX Runtime de um sistema e a biblioteca que sai dele.
#[derive(Debug, Clone)]
pub struct RuntimePackage {
    pub url: String,
    pub package_sha256: String,
    pub library: String,
    pub library_sha256: String,
}

/// Tudo o que a leitura precisa num sistema.
#[derive(Debug, Clone)]
pub struct Manifest {
    pub models: Vec<Download>,
    pub dictionary: String,
    pub dictionary_sha256: String,
    /// Modelo de onde o dicionário é gerado.
    pub dictionary_source: String,
    pub runtime: RuntimePackage,
}

/// Lista de arquivos do sistema (`std::env::consts::OS` e `ARCH`).
pub fn manifest_for(os: &str, arch: &str) -> Result<Manifest, String> {
    let (package, package_sha256, library, library_sha256) = match (os, arch) {
        ("macos", "x86_64") => (
            "onnxruntime-osx-x86_64-1.23.2.tgz",
            "d10359e16347b57d9959f7e80a225a5b4a66ed7d7e007274a15cae86836485a6",
            "libonnxruntime.1.23.2.dylib",
            "8c9c78de65ea3786f987c0d980e9c1b13a3a5fbc6b3e2965ba05b450e6e4c054",
        ),
        ("macos", "aarch64") => (
            "onnxruntime-osx-arm64-1.23.2.tgz",
            "b4d513ab2b26f088c66891dbbc1408166708773d7cc4163de7bdca0e9bbb7856",
            "libonnxruntime.1.23.2.dylib",
            "d306d2bc768540766c7ed8a1e0ff05d2870c77a934ebeee4a7bafa1b732ef299",
        ),
        ("linux", "x86_64") => (
            "onnxruntime-linux-x64-1.23.2.tgz",
            "1fa4dcaef22f6f7d5cd81b28c2800414350c10116f5fdd46a2160082551c5f9b",
            "libonnxruntime.so.1.23.2",
            "13ab8084954fa4a47c777880180b90810d6020f021441395712b48a75b74c68b",
        ),
        ("linux", "aarch64") => (
            "onnxruntime-linux-aarch64-1.23.2.tgz",
            "7c63c73560ed76b1fac6cff8204ffe34fe180e70d6582b5332ec094810241e5c",
            "libonnxruntime.so.1.23.2",
            "648ffa64fbe027ae27139109410900cf776a030dec2dbbac51053318cc44c286",
        ),
        _ => {
            return Err(format!(
                "Sistema sem suporte à leitura de imagem: {os} ({arch})."
            ))
        }
    };
    Ok(Manifest {
        models: MODELS
            .iter()
            .map(|(filename, url, sha256)| Download {
                filename: (*filename).into(),
                url: (*url).into(),
                sha256: (*sha256).into(),
            })
            .collect(),
        dictionary: DICTIONARY_FILE.into(),
        dictionary_sha256: DICTIONARY_SHA256.into(),
        dictionary_source: RECOGNITION_FILE.into(),
        runtime: RuntimePackage {
            url: format!("{RUNTIME_RELEASE}/{package}"),
            package_sha256: package_sha256.into(),
            library: library.into(),
            library_sha256: library_sha256.into(),
        },
    })
}

/// Lista de arquivos do sistema em que o programa está rodando.
pub fn current_manifest() -> Result<Manifest, String> {
    manifest_for(std::env::consts::OS, std::env::consts::ARCH)
}

/// Pasta dos arquivos: `EXTRATOR_OCR_DIR` ou `rust/ocr-assets` na raiz do projeto.
pub fn assets_dir() -> PathBuf {
    std::env::var_os(DIR_VARIABLE)
        .filter(|value| !value.is_empty())
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            crate::config::project_root()
                .join("rust")
                .join("ocr-assets")
        })
}

/// Confere que todos os arquivos estão na pasta e inteiros. Devolve o caminho
/// da biblioteca do ONNX Runtime.
pub fn verify(dir: &Path, manifest: &Manifest) -> Result<PathBuf, String> {
    let models = manifest
        .models
        .iter()
        .map(|model| (&model.filename, &model.sha256));
    let others = [
        (&manifest.dictionary, &manifest.dictionary_sha256),
        (&manifest.runtime.library, &manifest.runtime.library_sha256),
    ];
    for (filename, sha256) in models.chain(others) {
        let path = dir.join(filename);
        let problem = if !path.is_file() {
            "não foi encontrado"
        } else if !matches(&path, sha256) {
            "não confere com o esperado"
        } else {
            continue;
        };
        return Err(format!(
            "A leitura de imagem não está preparada: {filename} {problem} em {}. Rode: {PREPARE_COMMAND}",
            dir.display()
        ));
    }
    Ok(dir.join(&manifest.runtime.library))
}

/// Baixa, confere e guarda o que falta. O que já está certo não é baixado de novo.
///
/// `fetch` grava no destino o conteúdo do endereço pedido. Devolve os nomes dos
/// arquivos que foram postos no lugar.
pub fn prepare(
    dir: &Path,
    manifest: &Manifest,
    fetch: &dyn Fn(&str, &mut dyn Write) -> Result<(), String>,
) -> Result<Vec<String>, String> {
    fs::create_dir_all(dir)
        .map_err(|e| format!("Não foi possível criar a pasta {}: {e}", dir.display()))?;
    let mut written = Vec::new();

    for model in &manifest.models {
        let target = dir.join(&model.filename);
        if target.is_file() && matches(&target, &model.sha256) {
            continue;
        }
        let part = PartFile::new(dir, &model.filename);
        download(&model.url, &part.0, fetch)?;
        part.install(&target, &model.sha256, &model.filename)?;
        written.push(model.filename.clone());
    }

    let dictionary = dir.join(&manifest.dictionary);
    if !(dictionary.is_file() && matches(&dictionary, &manifest.dictionary_sha256)) {
        let model = fs::read(dir.join(&manifest.dictionary_source))
            .map_err(|e| format!("Não foi possível ler {}: {e}", manifest.dictionary_source))?;
        let text = dictionary_from_model(&model)?;
        let part = PartFile::new(dir, &manifest.dictionary);
        fs::write(&part.0, text)
            .map_err(|e| format!("Não foi possível gravar o dicionário: {e}"))?;
        part.install(
            &dictionary,
            &manifest.dictionary_sha256,
            &manifest.dictionary,
        )?;
        written.push(manifest.dictionary.clone());
    }

    let runtime = &manifest.runtime;
    let library = dir.join(&runtime.library);
    if !(library.is_file() && matches(&library, &runtime.library_sha256)) {
        let package = PartFile::new(dir, "onnxruntime.tgz");
        download(&runtime.url, &package.0, fetch)?;
        package.check(&runtime.package_sha256, "o pacote do ONNX Runtime")?;
        let part = PartFile::new(dir, &runtime.library);
        extract_library(&package.0, &runtime.library, &part.0)?;
        part.install(&library, &runtime.library_sha256, &runtime.library)?;
        written.push(runtime.library.clone());
    }

    Ok(written)
}

/// Arquivo temporário, apagado se não chegar ao lugar definitivo.
struct PartFile(PathBuf);

impl PartFile {
    fn new(dir: &Path, filename: &str) -> Self {
        Self(dir.join(format!("{filename}.{}.part", std::process::id())))
    }

    fn check(&self, sha256: &str, what: &str) -> Result<(), String> {
        let found =
            file_sha256(&self.0).map_err(|e| format!("Não foi possível ler {what}: {e}"))?;
        if found != sha256 {
            return Err(format!(
                "O conteúdo de {what} não confere (SHA-256 esperado {sha256}, recebido {found})."
            ));
        }
        Ok(())
    }

    fn install(&self, target: &Path, sha256: &str, what: &str) -> Result<(), String> {
        self.check(sha256, what)?;
        fs::rename(&self.0, target)
            .map_err(|e| format!("Não foi possível guardar {}: {e}", target.display()))
    }
}

impl Drop for PartFile {
    fn drop(&mut self) {
        // Depois do rename o temporário já não existe.
        let _ = fs::remove_file(&self.0);
    }
}

fn download(
    url: &str,
    target: &Path,
    fetch: &dyn Fn(&str, &mut dyn Write) -> Result<(), String>,
) -> Result<(), String> {
    let mut file = File::create(target)
        .map_err(|e| format!("Não foi possível criar {}: {e}", target.display()))?;
    fetch(url, &mut file).map_err(|e| format!("Falha ao baixar {url}: {e}"))?;
    file.flush()
        .map_err(|e| format!("Não foi possível gravar {}: {e}", target.display()))
}

fn extract_library(package: &Path, library: &str, target: &Path) -> Result<(), String> {
    let failed = |e: io::Error| format!("Não foi possível abrir o pacote do ONNX Runtime: {e}");
    let file = File::open(package).map_err(failed)?;
    let mut archive = tar::Archive::new(flate2::read::GzDecoder::new(file));
    for entry in archive.entries().map_err(failed)? {
        let mut entry = entry.map_err(failed)?;
        let wanted = entry.header().entry_type().is_file()
            && entry
                .path()
                .map_err(failed)?
                .ends_with(Path::new("lib").join(library));
        if wanted {
            // O destino é o nosso: o caminho de dentro do pacote não é usado.
            let mut output = File::create(target).map_err(failed)?;
            io::copy(&mut entry, &mut output).map_err(failed)?;
            return Ok(());
        }
    }
    Err(format!(
        "O pacote do ONNX Runtime não contém lib/{library}."
    ))
}

fn file_sha256(path: &Path) -> io::Result<String> {
    let mut file = File::open(path)?;
    let mut hasher = Sha256::new();
    let mut buffer = vec![0u8; 64 * 1024];
    loop {
        let read = file.read(&mut buffer)?;
        if read == 0 {
            break;
        }
        hasher.update(&buffer[..read]);
    }
    Ok(hasher
        .finalize()
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect())
}

fn matches(path: &Path, sha256: &str) -> bool {
    file_sha256(path)
        .map(|found| found == sha256)
        .unwrap_or(false)
}

/// Gera o dicionário a partir do metadado `character` do modelo de reconhecimento.
///
/// Um modelo ONNX é uma mensagem protobuf; os metadados são o campo 14, com a
/// chave no campo 1 e o valor no campo 2.
fn dictionary_from_model(model: &[u8]) -> Result<String, String> {
    for (number, entry) in ProtoFields(model) {
        if number != 14 {
            continue;
        }
        let field = |wanted| {
            ProtoFields(entry)
                .find(|(number, _)| *number == wanted)
                .map(|(_, value)| value)
        };
        if field(1) != Some(b"character".as_slice()) {
            continue;
        }
        let text = field(2)
            .and_then(|value| std::str::from_utf8(value).ok())
            .ok_or("O dicionário do modelo de reconhecimento não é um texto válido.")?;
        let mut dictionary = text.lines().collect::<Vec<_>>().join("\n");
        dictionary.push('\n');
        return Ok(dictionary);
    }
    Err("O modelo de reconhecimento não traz o dicionário (metadado 'character').".into())
}

/// Percorre os campos de tamanho variável de uma mensagem protobuf; os demais
/// são pulados, e um conteúdo cortado encerra a leitura.
struct ProtoFields<'a>(&'a [u8]);

impl<'a> ProtoFields<'a> {
    fn varint(&mut self) -> Option<u64> {
        let mut value = 0u64;
        for shift in (0..64).step_by(7) {
            let (&byte, rest) = self.0.split_first()?;
            self.0 = rest;
            value |= u64::from(byte & 0x7f) << shift;
            if byte & 0x80 == 0 {
                return Some(value);
            }
        }
        None
    }

    fn take(&mut self, length: u64) -> Option<&'a [u8]> {
        let length = usize::try_from(length).ok()?;
        if length > self.0.len() {
            return None;
        }
        let (taken, rest) = self.0.split_at(length);
        self.0 = rest;
        Some(taken)
    }
}

impl<'a> Iterator for ProtoFields<'a> {
    type Item = (u64, &'a [u8]);

    fn next(&mut self) -> Option<Self::Item> {
        loop {
            let tag = self.varint()?;
            match tag & 7 {
                0 => {
                    self.varint()?;
                }
                1 => {
                    self.take(8)?;
                }
                2 => {
                    let length = self.varint()?;
                    return Some((tag >> 3, self.take(length)?));
                }
                5 => {
                    self.take(4)?;
                }
                _ => return None,
            }
        }
    }
}
