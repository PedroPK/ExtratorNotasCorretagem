mod common;

use extrator_notas_corretagem::config::Config;
use extrator_notas_corretagem::export::export_operations;
use extrator_notas_corretagem::extract::process_pdf_path;
use std::fs;
use std::process::Command;

#[test]
fn rust_operations_match_python_reference_when_available() {
    let root = Config::load().project_root().to_path_buf();
    let zip = root
        .join("resouces")
        .join("inputNotasCorretagem")
        .join("drive-download-20261215T194304Z-1-001.zip");
    if !zip.exists() {
        let dir = common::temp_dir();
        let pdf = dir.join("Clear 2025 12.pdf");
        common::write_sample_pdf(
            &pdf,
            "04/12/2025",
            "1-BOVESPA C FRACIONARIO PETROBRAS ON 10 12,34 123,40 D",
        );
        let config = Config::load();
        let (ops, _) = process_pdf_path(&config, &pdf, None);
        assert!(!ops.is_empty());
        return;
    }

    let dir = common::temp_dir();
    let file = fs::File::open(&zip).unwrap();
    let mut archive = zip::ZipArchive::new(file).unwrap();
    let mut extracted = None;
    for index in 0..archive.len() {
        let mut entry = archive.by_index(index).unwrap();
        let entry_name = entry.name().unwrap().into_owned();
        if entry_name.to_ascii_lowercase().ends_with(".pdf") {
            let name = std::path::Path::new(&entry_name)
                .file_name()
                .unwrap()
                .to_string_lossy()
                .to_string();
            let dest = dir.join(&name);
            let mut out = fs::File::create(&dest).unwrap();
            std::io::copy(&mut entry, &mut out).unwrap();
            extracted = Some(dest);
            break;
        }
    }
    let pdf = extracted.expect("zip com PDF");
    let config = Config::load();
    let (rust_ops, _) = process_pdf_path(&config, &pdf, None);

    let script = format!(
        "import sys; sys.path.insert(0, r'{}'); import extratorNotasCorretagem as e; ops=e.processar_pdf(r'{}');\nprint('\\n'.join('{{}}|{{}}|{{}}|{{}}|{{}}'.format(o['Data'], o['Ticker'], o['Operação'], o['Quantidade'], o['Preço']) for o in ops))",
        root.join("src").display(),
        pdf.display()
    );
    let output = Command::new("python")
        .args(["-c", &script])
        .current_dir(&root)
        .output()
        .expect("python da referência");
    assert!(
        output.status.success(),
        "a referência Python falhou: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let python_lines: Vec<String> = String::from_utf8_lossy(&output.stdout)
        .lines()
        .map(|line| line.trim().to_string())
        .filter(|line| line.contains('|'))
        .collect();
    let mut rust_lines: Vec<String> = rust_ops
        .iter()
        .map(|op| format!("{}|{}|{}|{}|{}", op.data, op.ticker, op.operacao, op.quantidade, op.preco))
        .collect();
    let mut python_sorted = python_lines.clone();
    rust_lines.sort();
    python_sorted.sort();
    assert_eq!(
        rust_lines, python_sorted,
        "paridade de operações com a referência Python (rust={}, python={})",
        rust_lines.len(),
        python_sorted.len()
    );

    if !rust_ops.is_empty() {
        let exported = export_operations(&config, &rust_ops, Some("json"), None).unwrap();
        let json = fs::read_to_string(exported).unwrap();
        assert!(json.contains(&rust_ops[0].ticker));
    }
}
