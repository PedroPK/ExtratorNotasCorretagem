//! Listagem de PDF/ZIP com filtro de ano e ordenação.

use regex::Regex;
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;
use std::time::SystemTime;
use zip::ZipArchive;

#[derive(Debug, Clone)]
pub enum TaskKind {
    File { path: PathBuf },
    ZipEntry { zip: PathBuf, name: String },
}

#[derive(Debug, Clone)]
pub struct Task {
    pub kind: TaskKind,
    pub name: String,
    pub mtime: f64,
    pub ctime: f64,
}

#[derive(Debug, Clone)]
pub struct TaskBatch {
    pub path: PathBuf,
    pub tasks: Vec<Task>,
    pub ignored: usize,
    pub estimated: usize,
    pub error: Option<String>,
}

fn year_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\b((?:19|20)\d{2})\b").unwrap())
}

pub fn extract_year_from_filename(filename: &str) -> Option<i32> {
    year_re()
        .captures(filename)
        .and_then(|caps| caps.get(1))
        .and_then(|m| m.as_str().parse().ok())
}

pub fn should_process_file(filename: &str, target_year: Option<i32>) -> bool {
    match target_year {
        None => true,
        Some(year) => extract_year_from_filename(filename) == Some(year),
    }
}

fn system_time_secs(time: SystemTime) -> f64 {
    time.duration_since(SystemTime::UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

pub fn count_total_pdfs(path: &Path) -> usize {
    if path.is_file() && (path.extension().and_then(|e| e.to_str()) == Some("zip") || is_zip(path)) {
        return zip_pdf_count(path);
    }
    if path.is_dir() {
        let mut total = 0;
        if let Ok(entries) = fs::read_dir(path) {
            for entry in entries.flatten() {
                let name = entry.file_name().to_string_lossy().to_string();
                if name.to_ascii_lowercase().ends_with(".pdf") {
                    total += 1;
                } else if name.to_ascii_lowercase().ends_with(".zip") {
                    total += zip_pdf_count(&entry.path());
                }
            }
        }
        return total;
    }
    0
}

fn is_zip(path: &Path) -> bool {
    fs::File::open(path)
        .ok()
        .and_then(|file| ZipArchive::new(file).ok())
        .is_some()
}

fn zip_pdf_count(path: &Path) -> usize {
    let Ok(file) = fs::File::open(path) else {
        return 0;
    };
    let Ok(mut archive) = ZipArchive::new(file) else {
        return 0;
    };
    (0..archive.len())
        .filter(|index| {
            archive
                .by_index(*index)
                .ok()
                .map(|entry| {
                    entry
                        .name()
                        .is_ok_and(|name| name.to_ascii_lowercase().ends_with(".pdf"))
                })
                .unwrap_or(false)
        })
        .count()
}

pub fn montar_tarefas(path: &Path, year_filter: Option<i32>, sort_by: &str) -> TaskBatch {
    let resolved = path.to_path_buf();
    if !resolved.exists() {
        return TaskBatch {
            path: resolved,
            tasks: vec![],
            ignored: 0,
            estimated: 0,
            error: Some("missing".into()),
        };
    }
    let estimated = count_total_pdfs(&resolved);
    if estimated == 0 {
        return TaskBatch {
            path: resolved,
            tasks: vec![],
            ignored: 0,
            estimated: 0,
            error: Some("empty".into()),
        };
    }

    let mut tasks = Vec::new();
    let mut ignored = 0;

    if resolved.is_file() && (resolved.extension().and_then(|e| e.to_str()) == Some("zip") || is_zip(&resolved)) {
        collect_zip_tasks(&resolved, year_filter, &mut tasks, &mut ignored);
    } else if resolved.is_dir() {
        if let Ok(entries) = fs::read_dir(&resolved) {
            for entry in entries.flatten() {
                let name = entry.file_name().to_string_lossy().to_string();
                let full = entry.path();
                if name.to_ascii_lowercase().ends_with(".pdf") {
                    if should_process_file(&name, year_filter) {
                        let meta = fs::metadata(&full).ok();
                        tasks.push(Task {
                            kind: TaskKind::File { path: full },
                            name,
                            mtime: meta.as_ref().and_then(|m| m.modified().ok()).map(system_time_secs).unwrap_or(0.0),
                            ctime: meta.as_ref().and_then(|m| m.created().ok()).map(system_time_secs).unwrap_or(0.0),
                        });
                    } else {
                        ignored += 1;
                    }
                }
            }
        }
        if let Ok(entries) = fs::read_dir(&resolved) {
            for entry in entries.flatten() {
                let name = entry.file_name().to_string_lossy().to_string();
                if name.to_ascii_lowercase().ends_with(".zip") {
                    collect_zip_tasks(&entry.path(), year_filter, &mut tasks, &mut ignored);
                }
            }
        }
    } else {
        return TaskBatch {
            path: resolved,
            tasks: vec![],
            ignored: 0,
            estimated,
            error: Some("invalid".into()),
        };
    }

    match sort_by {
        "mtime" => tasks.sort_by(|a, b| a.mtime.partial_cmp(&b.mtime).unwrap_or(std::cmp::Ordering::Equal)),
        "ctime" => tasks.sort_by(|a, b| a.ctime.partial_cmp(&b.ctime).unwrap_or(std::cmp::Ordering::Equal)),
        _ => tasks.sort_by(|a, b| a.name.cmp(&b.name)),
    }

    TaskBatch {
        path: resolved,
        tasks,
        ignored,
        estimated,
        error: None,
    }
}

fn collect_zip_tasks(zip_path: &Path, year_filter: Option<i32>, tasks: &mut Vec<Task>, ignored: &mut usize) {
    let Ok(file) = fs::File::open(zip_path) else {
        return;
    };
    let Ok(mut archive) = ZipArchive::new(file) else {
        return;
    };
    let zip_meta = fs::metadata(zip_path).ok();
    let zip_mtime = zip_meta.as_ref().and_then(|m| m.modified().ok()).map(system_time_secs).unwrap_or(0.0);
    let zip_ctime = zip_meta.as_ref().and_then(|m| m.created().ok()).map(system_time_secs).unwrap_or(0.0);
    for index in 0..archive.len() {
        let Ok(entry) = archive.by_index(index) else {
            continue;
        };
        // A partir do zip 9, um nome de entrada ilegível é um erro: a entrada é ignorada.
        let Ok(name) = entry.name().map(|name| name.into_owned()) else {
            continue;
        };
        if !name.to_ascii_lowercase().ends_with(".pdf") {
            continue;
        }
        if should_process_file(&name, year_filter) {
            let base = Path::new(&name)
                .file_name()
                .map(|n| n.to_string_lossy().to_string())
                .unwrap_or(name.clone());
            tasks.push(Task {
                kind: TaskKind::ZipEntry {
                    zip: zip_path.to_path_buf(),
                    name,
                },
                name: base,
                mtime: zip_mtime,
                ctime: zip_ctime,
            });
        } else {
            *ignored += 1;
        }
    }
}

pub fn read_zip_entry(zip_path: &Path, name: &str) -> std::io::Result<Vec<u8>> {
    let file = fs::File::open(zip_path)?;
    let mut archive = ZipArchive::new(file).map_err(|e| std::io::Error::new(std::io::ErrorKind::InvalidData, e))?;
    let mut entry = archive
        .by_name(name)
        .map_err(|e| std::io::Error::new(std::io::ErrorKind::NotFound, e))?;
    let mut buffer = Vec::new();
    entry.read_to_end(&mut buffer)?;
    Ok(buffer)
}
