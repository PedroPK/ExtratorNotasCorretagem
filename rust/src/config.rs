//! Leitura de `resouces/application.properties` e dos arquivos de mapeamento.

use std::collections::HashMap;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

const DEFAULTS: &[(&str, &str)] = &[
    ("pdf.password", ""),
    ("logging.level", "INFO"),
    ("output.format", "xlsx"),
    ("input.folder", "resouces/inputNotasCorretagem"),
    ("output.folder", "resouces/output"),
    ("logs.folder", "resouces/output/logs"),
    ("stats.folder", "resouces/output/stats"),
    ("orchestration.enabled", "false"),
    ("orchestration.workers", "2"),
    ("orchestration.jobs.folder", "resouces/output/jobs"),
];

/// Configuração carregada do arquivo `.properties` da aplicação.
#[derive(Debug, Clone)]
pub struct Config {
    values: HashMap<String, String>,
    project_root: PathBuf,
}

impl Config {
    /// Carrega a configuração a partir da raiz do projeto.
    pub fn load() -> Self {
        Self::load_from_root(&project_root())
    }

    /// Carrega a configuração a partir de uma raiz explícita.
    pub fn load_from_root(root: &Path) -> Self {
        let mut values = HashMap::new();
        for (key, value) in DEFAULTS {
            values.insert((*key).to_string(), (*value).to_string());
        }

        let candidates = [
            root.join("resouces").join("application.properties"),
            root.join("application.properties"),
            root.join("src").join("application.properties"),
        ];
        for path in candidates {
            if path.is_file() {
                load_properties_into(&path, &mut values);
                break;
            }
        }

        Self {
            values,
            project_root: root.to_path_buf(),
        }
    }

    pub fn get(&self, key: &str) -> Option<&str> {
        self.values.get(key).map(String::as_str)
    }

    pub fn get_or<'a>(&'a self, key: &str, default: &'a str) -> &'a str {
        self.get(key).unwrap_or(default)
    }

    pub fn pdf_password(&self) -> Option<String> {
        let password = self.get_or("pdf.password", "");
        if password.is_empty() {
            None
        } else {
            Some(password.to_string())
        }
    }

    pub fn output_format(&self) -> String {
        self.get_or("output.format", "xlsx").to_ascii_lowercase()
    }

    pub fn input_folder(&self) -> PathBuf {
        self.resolve_path(self.get_or("input.folder", "resouces/inputNotasCorretagem"))
    }

    pub fn output_folder(&self) -> PathBuf {
        self.resolve_path(self.get_or("output.folder", "resouces/output"))
    }

    pub fn logs_folder(&self) -> PathBuf {
        self.resolve_path(self.get_or("logs.folder", "resouces/output/logs"))
    }

    pub fn stats_folder(&self) -> PathBuf {
        self.resolve_path(self.get_or("stats.folder", "resouces/output/stats"))
    }

    pub fn jobs_folder(&self) -> PathBuf {
        self.resolve_path(self.get_or("orchestration.jobs.folder", "resouces/output/jobs"))
    }

    pub fn project_root(&self) -> &Path {
        &self.project_root
    }

    /// Resolve um caminho relativo sempre a partir da raiz do projeto.
    pub fn resolve_path(&self, relative: &str) -> PathBuf {
        let path = Path::new(relative);
        if path.is_absolute() {
            path.to_path_buf()
        } else {
            self.project_root.join(path)
        }
    }

    /// Carrega `tickerMapping.properties` em `resouces/` ou na raiz.
    pub fn ticker_mapping(&self) -> HashMap<String, String> {
        let mut mapping = HashMap::new();
        let candidates = [
            self.project_root.join("resouces").join("tickerMapping.properties"),
            self.project_root.join("tickerMapping.properties"),
        ];
        for path in candidates {
            if path.is_file() {
                load_properties_into(&path, &mut mapping);
                break;
            }
        }
        mapping
    }
}

fn load_properties_into(path: &Path, target: &mut HashMap<String, String>) {
    let Ok(content) = fs::read_to_string(path) else {
        return;
    };
    for raw in content.lines() {
        let line = raw.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        if let Some((key, value)) = line.split_once('=') {
            target.insert(key.trim().to_string(), value.trim().to_string());
        }
    }
}

/// Localiza a raiz do repositório procurando `resouces/application.properties`.
pub fn project_root() -> PathBuf {
    if let Ok(cwd) = env::current_dir() {
        if let Some(found) = find_root_from(&cwd) {
            return found;
        }
    }
    if let Ok(exe) = env::current_exe() {
        if let Some(parent) = exe.parent() {
            if let Some(found) = find_root_from(parent) {
                return found;
            }
        }
    }
    env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
}

fn find_root_from(start: &Path) -> Option<PathBuf> {
    for ancestor in start.ancestors() {
        if ancestor.join("resouces").join("application.properties").is_file() {
            return Some(ancestor.to_path_buf());
        }
        if ancestor.join("Cargo.toml").is_file()
            && ancestor
                .parent()
                .map(|parent| parent.join("resouces").join("application.properties").is_file())
                .unwrap_or(false)
        {
            return ancestor.parent().map(Path::to_path_buf);
        }
    }
    None
}
