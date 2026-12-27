//! Preparação da leitura de imagem com arquivos locais pequenos, sem rede.

use std::cell::RefCell;
use std::collections::HashMap;
use std::fs;
use std::io::Write;
use std::path::Path;

use extrator_notas_corretagem::ocr_assets::{
    manifest_for, prepare, verify, Download, Manifest, RuntimePackage, PREPARE_COMMAND,
};
use sha2::{Digest, Sha256};

const LIBRARY: &str = "libfalsa.so";
const DICTIONARY: &str = "dicionario.txt";

fn sha256(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

/// Campo protobuf de tamanho variável (menor que 128 bytes).
fn field(number: u8, value: &[u8]) -> Vec<u8> {
    let mut out = vec![number << 3 | 2, value.len() as u8];
    out.extend_from_slice(value);
    out
}

/// Modelo ONNX mínimo: um campo numérico, um grafo ignorado e dois metadados.
fn fake_recognition_model() -> Vec<u8> {
    let mut model = vec![0x08, 0x07];
    model.extend(field(7, b"grafo"));
    for (key, value) in [("outro", "x"), ("character", "a\nb\nR$")] {
        let mut entry = field(1, key.as_bytes());
        entry.extend(field(2, value.as_bytes()));
        model.extend(field(14, &entry));
    }
    model
}

fn package(library: &[u8]) -> Vec<u8> {
    let encoder = flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::fast());
    let mut archive = tar::Builder::new(encoder);
    let mut header = tar::Header::new_gnu();
    header.set_size(library.len() as u64);
    header.set_mode(0o755);
    header.set_cksum();
    archive
        .append_data(&mut header, format!("./pacote/lib/{LIBRARY}"), library)
        .unwrap();
    archive.into_inner().unwrap().finish().unwrap()
}

struct Fixture {
    manifest: Manifest,
    remote: HashMap<String, Vec<u8>>,
    requested: RefCell<Vec<String>>,
}

impl Fixture {
    fn new() -> Self {
        let model = fake_recognition_model();
        let library = b"biblioteca falsa".to_vec();
        let archive = package(&library);
        let manifest = Manifest {
            models: vec![Download {
                filename: "reconhecimento.onnx".into(),
                url: "local://modelo".into(),
                sha256: sha256(&model),
            }],
            dictionary: DICTIONARY.into(),
            dictionary_sha256: sha256(b"a\nb\nR$\n"),
            dictionary_source: "reconhecimento.onnx".into(),
            runtime: RuntimePackage {
                url: "local://runtime".into(),
                package_sha256: sha256(&archive),
                library: LIBRARY.into(),
                library_sha256: sha256(&library),
            },
        };
        let remote = HashMap::from([
            ("local://modelo".to_string(), model),
            ("local://runtime".to_string(), archive),
        ]);
        Self {
            manifest,
            remote,
            requested: RefCell::new(Vec::new()),
        }
    }

    fn prepare(&self, dir: &Path) -> Result<Vec<String>, String> {
        prepare(dir, &self.manifest, &|url, output: &mut dyn Write| {
            self.requested.borrow_mut().push(url.to_string());
            output
                .write_all(&self.remote[url])
                .map_err(|e| e.to_string())
        })
    }
}

fn names(dir: &Path) -> Vec<String> {
    let mut names: Vec<String> = fs::read_dir(dir)
        .unwrap()
        .map(|entry| entry.unwrap().file_name().to_string_lossy().into_owned())
        .collect();
    names.sort();
    names
}

#[test]
fn matching_hashes_put_every_file_in_place() {
    let dir = tempfile::tempdir().unwrap();
    let fixture = Fixture::new();

    let written = fixture.prepare(dir.path()).unwrap();

    assert_eq!(written, ["reconhecimento.onnx", DICTIONARY, LIBRARY]);
    assert_eq!(
        names(dir.path()),
        [DICTIONARY, LIBRARY, "reconhecimento.onnx"]
    );
    assert_eq!(
        verify(dir.path(), &fixture.manifest).unwrap(),
        dir.path().join(LIBRARY)
    );
}

#[test]
fn wrong_hash_is_refused_at_download_and_before_loading() {
    let dir = tempfile::tempdir().unwrap();
    let mut fixture = Fixture::new();
    fixture
        .remote
        .insert("local://modelo".into(), b"adulterado".to_vec());

    let error = fixture.prepare(dir.path()).unwrap_err();
    assert!(error.contains("não confere"), "{error}");
    assert!(!dir.path().join("reconhecimento.onnx").exists());

    let fixture = Fixture::new();
    fixture.prepare(dir.path()).unwrap();
    fs::write(dir.path().join(LIBRARY), b"trocada").unwrap();

    let error = verify(dir.path(), &fixture.manifest).unwrap_err();
    assert!(error.contains(LIBRARY), "{error}");
    assert!(error.contains("não confere"), "{error}");
    assert!(error.contains(PREPARE_COMMAND), "{error}");
}

#[test]
fn temporary_files_are_removed_after_a_failure() {
    let dir = tempfile::tempdir().unwrap();
    let fixture = Fixture::new();

    let interrupted = prepare(dir.path(), &fixture.manifest, &|_, output| {
        output.write_all(b"pela metade").unwrap();
        Err("conexão caiu".into())
    });
    assert!(interrupted.unwrap_err().contains("conexão caiu"));
    assert!(names(dir.path()).is_empty());

    let mut fixture = Fixture::new();
    fixture
        .remote
        .insert("local://runtime".into(), b"outro pacote".to_vec());
    assert!(fixture.prepare(dir.path()).is_err());
    assert_eq!(names(dir.path()), [DICTIONARY, "reconhecimento.onnx"]);
}

#[test]
fn running_again_downloads_only_what_is_missing() {
    let dir = tempfile::tempdir().unwrap();
    let fixture = Fixture::new();
    fixture.prepare(dir.path()).unwrap();
    fixture.requested.borrow_mut().clear();

    assert!(fixture.prepare(dir.path()).unwrap().is_empty());
    assert!(fixture.requested.borrow().is_empty());

    fs::remove_file(dir.path().join(LIBRARY)).unwrap();
    assert_eq!(fixture.prepare(dir.path()).unwrap(), [LIBRARY]);
    assert_eq!(*fixture.requested.borrow(), ["local://runtime"]);
}

#[test]
fn dictionary_comes_from_the_recognition_model_metadata() {
    let dir = tempfile::tempdir().unwrap();
    let fixture = Fixture::new();
    fixture.prepare(dir.path()).unwrap();
    assert_eq!(
        fs::read_to_string(dir.path().join(DICTIONARY)).unwrap(),
        "a\nb\nR$\n"
    );

    let other = tempfile::tempdir().unwrap();
    let mut fixture = Fixture::new();
    let without_metadata = vec![0x08, 0x07];
    fixture.manifest.models[0].sha256 = sha256(&without_metadata);
    fixture
        .remote
        .insert("local://modelo".into(), without_metadata);
    let error = fixture.prepare(other.path()).unwrap_err();
    assert!(error.contains("character"), "{error}");
    assert!(!other.path().join(DICTIONARY).exists());
}

#[test]
fn only_mac_and_linux_on_x86_64_and_arm64_are_supported() {
    for (os, arch) in [
        ("macos", "x86_64"),
        ("macos", "aarch64"),
        ("linux", "x86_64"),
        ("linux", "aarch64"),
    ] {
        let manifest = manifest_for(os, arch).unwrap();
        assert_eq!(manifest.models.len(), 3);
        assert!(manifest.runtime.url.contains("v1.23.2"));
    }
    for (os, arch) in [("windows", "x86_64"), ("linux", "riscv64")] {
        let error = manifest_for(os, arch).unwrap_err();
        assert!(error.contains("sem suporte"), "{error}");
        assert!(error.contains(arch), "{error}");
    }
}
