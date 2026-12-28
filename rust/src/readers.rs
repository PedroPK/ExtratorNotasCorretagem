//! Leitura em processos que podem ser encerrados no meio.
//!
//! O próprio executável roda num modo leitor oculto ([`READER_FLAG`]), recebe os
//! pedidos pela entrada padrão e responde pela saída padrão. Os processos são
//! reaproveitados; com a parada pedida, o que está lendo é encerrado. A senha dos
//! PDFs não passa por aqui: o leitor lê a configuração por conta própria.

use crate::config::Config;
use crate::listing::{Task, TaskKind};
use crate::model::{FileMetrics, Operation};
use crate::ocr::process_image_bytes;
use crate::pipeline::{read_isolated, FileReader, INTERRUPTED};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashMap;
use std::ffi::OsString;
use std::io::{BufRead, BufReader, Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::mpsc::{self, RecvTimeoutError};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant};

/// Argumento que põe o executável no modo leitor.
pub const READER_FLAG: &str = "--leitor";
pub const STUCK_MESSAGE: &str = "Não foi possível encerrar a leitura.";
pub const DIED_MESSAGE: &str = "O processo de leitura terminou de forma inesperada.";

/// Começo das linhas de resposta; o resto da saída do leitor é ignorado.
const REPLY_PREFIX: &str = "@leitor ";
const POLL: Duration = Duration::from_millis(100);
const EXIT_WAIT: Duration = Duration::from_millis(500);
const KILL_WAIT: Duration = Duration::from_secs(2);

#[derive(Debug, Serialize, Deserialize)]
enum Request {
    Task {
        root: PathBuf,
        /// Caminho do PDF ou do ZIP.
        path: PathBuf,
        entry: Option<String>,
        name: String,
    },
    /// Os bytes da imagem vêm logo depois da linha do pedido.
    Image {
        length: usize,
        payment_date: Option<String>,
    },
}

/// Operação com os campos que a exportação omite e a reconciliação usa.
#[derive(Debug, Serialize, Deserialize)]
struct WireOperation {
    operation: Operation,
    origem: String,
    arquivo: String,
    pagina: Option<i32>,
}

#[derive(Debug, Serialize, Deserialize)]
enum Reply {
    Task {
        operations: Vec<WireOperation>,
        metrics: FileMetrics,
    },
    Image(Result<Value, String>),
}

/// Laço do processo leitor. Termina quando a aplicação fecha a entrada.
pub fn serve(input: impl Read, mut output: impl Write) {
    let mut input = BufReader::new(input);
    loop {
        let mut line = String::new();
        if input.read_line(&mut line).unwrap_or(0) == 0 {
            return;
        }
        let reply = match serde_json::from_str::<Request>(&line) {
            Ok(Request::Task {
                root,
                path,
                entry,
                name,
            }) => read_file(&root, path, entry, name),
            Ok(Request::Image {
                length,
                payment_date,
            }) => {
                let mut bytes = vec![0; length];
                if input.read_exact(&mut bytes).is_err() {
                    return;
                }
                Reply::Image(process_image_bytes(&bytes, payment_date.as_deref()))
            }
            Err(error) => {
                eprintln!("Pedido de leitura inválido: {error}");
                return;
            }
        };
        let sent = serde_json::to_string(&reply)
            .map_err(std::io::Error::from)
            .and_then(|text| writeln!(output, "{REPLY_PREFIX}{text}"))
            .and_then(|()| output.flush());
        if sent.is_err() {
            return;
        }
    }
}

fn read_file(root: &Path, path: PathBuf, entry: Option<String>, name: String) -> Reply {
    let kind = match entry {
        Some(entry) => TaskKind::ZipEntry {
            zip: path,
            name: entry,
        },
        None => TaskKind::File { path },
    };
    let task = Task {
        kind,
        name,
        mtime: 0.0,
        ctime: 0.0,
    };
    let (operations, metrics) = read_isolated(&Config::load_from_root(root), &task, &None);
    Reply::Task {
        operations: operations
            .into_iter()
            .map(|operation| WireOperation {
                origem: operation.origem.clone(),
                arquivo: operation.arquivo.clone(),
                pagina: operation.pagina,
                operation,
            })
            .collect(),
        metrics,
    }
}

enum Failure {
    Interrupted,
    Died(String),
}

struct Reader {
    child: Child,
    input: Option<ChildStdin>,
    replies: mpsc::Receiver<String>,
}

impl Reader {
    fn ask(
        &mut self,
        request: &Request,
        bytes: &[u8],
        stop: &dyn Fn() -> bool,
    ) -> Result<Reply, Failure> {
        let died = |error: std::io::Error| Failure::Died(error.to_string());
        let input = self
            .input
            .as_mut()
            .ok_or_else(|| Failure::Died("entrada fechada".into()))?;
        let line = serde_json::to_string(request).map_err(|error| died(error.into()))?;
        writeln!(input, "{line}")
            .and_then(|()| input.write_all(bytes))
            .and_then(|()| input.flush())
            .map_err(died)?;
        loop {
            if stop() {
                return Err(Failure::Interrupted);
            }
            match self.replies.recv_timeout(POLL) {
                Ok(line) => return serde_json::from_str(&line).map_err(|error| died(error.into())),
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => {
                    return Err(Failure::Died("saída fechada".into()))
                }
            }
        }
    }

    /// Encerra o processo; falso quando ele continua vivo.
    fn kill(&mut self) -> bool {
        self.input = None;
        if let Err(error) = self.child.kill() {
            eprintln!("Erro ao encerrar o leitor {}: {error}", self.child.id());
        }
        exited(&mut self.child, KILL_WAIT)
    }
}

fn exited(child: &mut Child, limit: Duration) -> bool {
    let deadline = Instant::now() + limit;
    loop {
        match child.try_wait() {
            Ok(Some(_)) => return true,
            _ if Instant::now() >= deadline => return false,
            _ => std::thread::sleep(Duration::from_millis(10)),
        }
    }
}

#[derive(Default)]
struct State {
    /// Por tipo de leitura, para o motor de imagem continuar carregado.
    idle: HashMap<&'static str, Vec<Reader>>,
    stuck: Vec<Child>,
}

/// Leitores ociosos e os que não puderam ser encerrados.
pub struct ReaderPool {
    program: PathBuf,
    args: Vec<OsString>,
    envs: Vec<(OsString, OsString)>,
    state: Mutex<State>,
}

impl ReaderPool {
    pub fn new(program: PathBuf, args: Vec<OsString>, envs: Vec<(OsString, OsString)>) -> Self {
        Self {
            program,
            args,
            envs,
            state: Mutex::default(),
        }
    }

    /// Este executável no modo leitor. O caminho é guardado na subida.
    pub fn for_current_exe() -> std::io::Result<Self> {
        Ok(Self::new(
            std::env::current_exe()?,
            vec![READER_FLAG.into()],
            Vec::new(),
        ))
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner())
    }

    fn spawn(&self) -> std::io::Result<Reader> {
        let mut child = Command::new(&self.program)
            .args(&self.args)
            .envs(self.envs.iter().map(|(key, value)| (key, value)))
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()?;
        let input = child.stdin.take();
        let output = child.stdout.take();
        let (sender, replies) = mpsc::channel();
        let reader = Reader {
            child,
            input,
            replies,
        };
        let listening = std::thread::Builder::new().spawn(move || {
            let lines = output
                .into_iter()
                .flat_map(|out| BufReader::new(out).lines());
            for line in lines.map_while(Result::ok) {
                // A resposta pode vir depois de outro texto na mesma linha.
                if let Some((_, reply)) = line.split_once(REPLY_PREFIX) {
                    if sender.send(reply.to_string()).is_err() {
                        break;
                    }
                }
            }
        });
        match listening {
            Ok(_) => Ok(reader),
            Err(error) => {
                let mut reader = reader;
                reader.kill();
                Err(error)
            }
        }
    }

    /// `None` quando a parada foi pedida e a leitura foi encerrada.
    fn run(
        &self,
        key: &'static str,
        request: &Request,
        bytes: &[u8],
        stop: &dyn Fn() -> bool,
    ) -> Option<Result<Reply, String>> {
        if stop() {
            return None;
        }
        let idle = {
            let mut state = self.state();
            let idle = state.idle.entry(key).or_default();
            // Um leitor ocioso que já saiu é descartado.
            std::iter::from_fn(|| idle.pop()).find_map(|mut reader| {
                matches!(reader.child.try_wait(), Ok(None)).then_some(reader)
            })
        };
        let mut reader = match idle.map_or_else(|| self.spawn(), Ok) {
            Ok(reader) => reader,
            Err(error) => return Some(Err(format!("{DIED_MESSAGE} {error}"))),
        };
        match reader.ask(request, bytes, stop) {
            Ok(reply) => {
                self.state().idle.entry(key).or_default().push(reader);
                Some(Ok(reply))
            }
            Err(failure) => {
                if !reader.kill() {
                    eprintln!("{STUCK_MESSAGE} Processo {}.", reader.child.id());
                    self.state().stuck.push(reader.child);
                }
                match failure {
                    Failure::Interrupted => None,
                    Failure::Died(reason) => Some(Err(format!("{DIED_MESSAGE} {reason}"))),
                }
            }
        }
    }

    /// Lê um arquivo de notas; `None` quando a parada foi pedida.
    pub fn read_task(
        &self,
        config: &Config,
        task: &Task,
        stop: &dyn Fn() -> bool,
    ) -> Option<(Vec<Operation>, FileMetrics)> {
        let (path, entry) = match &task.kind {
            TaskKind::File { path } => (path.clone(), None),
            TaskKind::ZipEntry { zip, name } => (zip.clone(), Some(name.clone())),
        };
        let request = Request::Task {
            root: config.project_root().to_path_buf(),
            path,
            entry,
            name: task.name.clone(),
        };
        Some(match self.run("task", &request, &[], stop)? {
            Ok(Reply::Task {
                operations,
                metrics,
            }) => (
                operations
                    .into_iter()
                    .map(|wire| Operation {
                        origem: wire.origem,
                        arquivo: wire.arquivo,
                        pagina: wire.pagina,
                        ..wire.operation
                    })
                    .collect(),
                metrics,
            ),
            Ok(Reply::Image(_)) => failed(task, DIED_MESSAGE.into()),
            Err(error) => failed(task, error),
        })
    }

    /// Lê uma imagem; `None` quando a parada foi pedida.
    pub fn read_image(
        &self,
        bytes: &[u8],
        payment_date: Option<&str>,
        stop: &dyn Fn() -> bool,
    ) -> Option<Result<Value, String>> {
        let request = Request::Image {
            length: bytes.len(),
            payment_date: payment_date.map(str::to_string),
        };
        Some(match self.run("image", &request, bytes, stop)? {
            Ok(Reply::Image(result)) => result,
            Ok(Reply::Task { .. }) => Err(DIED_MESSAGE.into()),
            Err(error) => Err(error),
        })
    }

    /// Leitura de arquivo para um processamento. Interrompida, devolve as
    /// métricas com o status [`INTERRUPTED`], que o processamento não conta.
    pub fn file_reader(self: &Arc<Self>, stop: Arc<dyn Fn() -> bool + Send + Sync>) -> FileReader {
        let pool = Arc::clone(self);
        Arc::new(move |config, task| {
            pool.read_task(config, task, stop.as_ref())
                .unwrap_or_else(|| {
                    let (operations, mut metrics) = failed(task, "Leitura interrompida.".into());
                    metrics.status = INTERRUPTED.into();
                    (operations, metrics)
                })
        })
    }

    /// Verdadeiro enquanto há leitura que não foi possível encerrar.
    pub fn stuck(&self) -> bool {
        let mut state = self.state();
        state
            .stuck
            .retain_mut(|child| !matches!(child.try_wait(), Ok(Some(_))));
        !state.stuck.is_empty()
    }

    /// Encerra os leitores ociosos, antes de reiniciar ou encerrar a aplicação.
    pub fn close_all(&self) {
        let idle = std::mem::take(&mut self.state().idle);
        for mut reader in idle.into_values().flatten() {
            // Com a entrada fechada, o leitor sai sozinho.
            reader.input = None;
            if !exited(&mut reader.child, EXIT_WAIT) {
                reader.kill();
            }
        }
    }

    /// Quantos leitores esperam um pedido.
    pub fn idle(&self) -> usize {
        self.state().idle.values().map(Vec::len).sum()
    }
}

impl Drop for ReaderPool {
    fn drop(&mut self) {
        self.close_all();
    }
}

fn failed(task: &Task, error: String) -> (Vec<Operation>, FileMetrics) {
    (
        Vec::new(),
        FileMetrics {
            file_name: task.name.clone(),
            status: "error".into(),
            page_count: 0,
            records_extracted: 0,
            elapsed_seconds: 0.0,
            avg_seconds_per_page: 0.0,
            avg_seconds_per_record: 0.0,
            pages: vec![],
            error: Some(error),
        },
    )
}
