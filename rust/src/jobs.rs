//! Gerenciador dos processamentos em memória.
//!
//! Um lock só protege o sinal de parada, a fase, o status e a ação do sistema
//! pendente. O ponto sem volta ([`JobManager::begin_commit`]) e o pedido de
//! interrupção ([`JobManager::request_stop`]) disputam esse lock: quem chega
//! primeiro vence.

use serde_json::{json, Value};
use std::collections::HashMap;
use std::sync::{Mutex, MutexGuard};
use std::time::{Duration, Instant};

pub const STOPPING_MESSAGE: &str = "Aguarde. Terminando o arquivo em leitura...";
pub const CANCELLED_MESSAGE: &str = "Processamento interrompido. Parciais descartados.";
pub const STOP_FAILED_MESSAGE: &str = "Falha ao interromper o processamento.";

const IDLE_POLL: Duration = Duration::from_millis(50);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum JobKind {
    Notes,
    Image,
}

impl JobKind {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Notes => "notes",
            Self::Image => "image",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum JobStatus {
    Queued,
    Running,
    Cancelling,
    Cancelled,
    Completed,
    Failed,
}

impl JobStatus {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Queued => "queued",
            Self::Running => "running",
            Self::Cancelling => "cancelling",
            Self::Cancelled => "cancelled",
            Self::Completed => "completed",
            Self::Failed => "failed",
        }
    }

    pub fn is_active(self) -> bool {
        matches!(self, Self::Queued | Self::Running | Self::Cancelling)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Phase {
    Processing,
    Writing,
}

impl Phase {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Processing => "processing",
            Self::Writing => "writing",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SystemAction {
    Reboot,
    Shutdown,
}

impl SystemAction {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Reboot => "reboot",
            Self::Shutdown => "shutdown",
        }
    }

    fn gerund(self) -> &'static str {
        match self {
            Self::Reboot => "reiniciando",
            Self::Shutdown => "encerrando",
        }
    }
}

#[derive(Debug, Clone)]
pub struct Job {
    pub job_id: String,
    pub kind: JobKind,
    pub status: JobStatus,
    pub phase: Phase,
    pub cancel_requested: bool,
    pub message: String,
    pub started_at: Option<Instant>,
    pub total_files: u64,
    pub processed_files: u64,
    pub failed_files: u64,
    pub current_file: String,
    pub workers: u64,
    pub active_files: Vec<String>,
    pub worker_states: Vec<Value>,
    pub result: Option<Value>,
    pub error: Option<String>,
}

impl Job {
    /// Formato do `Job` no contrato C1.
    pub fn payload(&self) -> Value {
        let total = self.total_files;
        let processed = self.processed_files;
        let percent = if total > 0 {
            ((processed as f64 / total as f64) * 100.0)
                .round()
                .min(100.0) as u64
        } else {
            0
        };
        let elapsed = self
            .started_at
            .map(|start| (start.elapsed().as_secs_f64() * 10.0).round() / 10.0)
            .unwrap_or(0.0);
        let eta = (total > 0 && processed > 0 && processed < total && elapsed > 0.0).then(|| {
            (elapsed / processed as f64 * (total - processed) as f64 * 10.0).round() / 10.0
        });
        json!({
            "job_id": self.job_id,
            "kind": self.kind.as_str(),
            "phase": self.phase.as_str(),
            "status": self.status.as_str(),
            "message": self.message,
            "current_file": self.current_file,
            "workers": self.workers,
            "active_files": self.active_files,
            "worker_states": self.worker_states,
            "processed_files": processed,
            "failed_files": self.failed_files,
            "total_files": total,
            "progress_percent": percent,
            "elapsed_seconds": elapsed,
            "eta_seconds": eta,
            "result": self.result,
            "error": self.error,
        })
    }

    fn clear_activity(&mut self) {
        self.current_file.clear();
        self.workers = 0;
        self.active_files.clear();
        self.worker_states.clear();
    }
}

/// Campos que a leitura pode atualizar. Não há como mudar o status por aqui.
#[derive(Debug, Clone, Default)]
pub struct Progress {
    pub message: Option<String>,
    pub current_file: Option<String>,
    pub total_files: Option<u64>,
    pub processed_files: Option<u64>,
    pub failed_files: Option<u64>,
    pub workers: Option<u64>,
    pub active_files: Option<Vec<String>>,
    pub worker_states: Option<Vec<Value>>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Outcome {
    Completed { result: Value, message: String },
    Failed { error: String, message: String },
    Cancelled { message: Option<String> },
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum StartError {
    /// Já existe um processamento ativo.
    Busy { job_id: String },
    /// Há um Reiniciar ou Encerrar pendente.
    Stopping {
        action: SystemAction,
        job_id: Option<String>,
    },
}

impl StartError {
    pub fn detail(&self) -> String {
        match self {
            Self::Busy { .. } => "Já há um processamento em andamento.".into(),
            Self::Stopping { action, .. } => format!("A aplicação está {}.", action.gerund()),
        }
    }

    pub fn job_id(&self) -> Option<&str> {
        match self {
            Self::Busy { job_id } => Some(job_id),
            Self::Stopping { job_id, .. } => job_id.as_deref(),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct JobNotFound;

/// Já há a outra ação do sistema pendente.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ActionPending(pub SystemAction);

impl ActionPending {
    pub fn detail(&self) -> String {
        format!("A aplicação já está {}.", self.0.gerund())
    }
}

/// Resposta ao registro de Reiniciar ou Encerrar.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Blocked {
    /// Falso quando a mesma ação já estava pendente.
    pub created: bool,
    pub interrupting_job: Option<String>,
}

#[derive(Default)]
struct Inner {
    jobs: HashMap<String, Job>,
    latest: Option<String>,
    app_action: Option<SystemAction>,
    app_action_job: Option<String>,
    app_action_error: Option<String>,
}

impl Inner {
    fn active_job_id(&self) -> Option<String> {
        self.jobs
            .values()
            .find(|job| job.status.is_active())
            .map(|job| job.job_id.clone())
    }
}

/// Único dono das mudanças de estado dos processamentos.
#[derive(Default)]
pub struct JobManager {
    inner: Mutex<Inner>,
}

impl JobManager {
    pub fn new() -> Self {
        Self::default()
    }

    fn lock(&self) -> MutexGuard<'_, Inner> {
        // Um pânico em outra thread não pode travar a aplicação inteira.
        self.inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner())
    }

    pub fn has_active_job(&self) -> bool {
        self.lock().active_job_id().is_some()
    }

    pub fn start(
        &self,
        kind: JobKind,
        total_files: u64,
        message: &str,
    ) -> Result<String, StartError> {
        let mut inner = self.lock();
        let active = inner.active_job_id();
        if let Some(action) = inner.app_action {
            return Err(StartError::Stopping {
                action,
                job_id: active,
            });
        }
        if let Some(job_id) = active {
            return Err(StartError::Busy { job_id });
        }
        let job_id = uuid::Uuid::new_v4().simple().to_string();
        let job = Job {
            job_id: job_id.clone(),
            kind,
            status: JobStatus::Queued,
            phase: Phase::Processing,
            cancel_requested: false,
            message: message.to_string(),
            started_at: None,
            total_files,
            processed_files: 0,
            failed_files: 0,
            current_file: String::new(),
            workers: 0,
            active_files: Vec::new(),
            worker_states: Vec::new(),
            result: None,
            error: None,
        };
        inner.jobs.insert(job_id.clone(), job);
        inner.latest = Some(job_id.clone());
        Ok(job_id)
    }

    /// Só passa de `queued` para `running`.
    pub fn mark_running(&self, job_id: &str, message: &str) -> bool {
        let mut inner = self.lock();
        match inner.jobs.get_mut(job_id) {
            Some(job) if job.status == JobStatus::Queued => {
                job.status = JobStatus::Running;
                job.message = message.to_string();
                job.started_at = Some(Instant::now());
                true
            }
            _ => false,
        }
    }

    pub fn update_progress(&self, job_id: &str, progress: Progress) {
        let mut inner = self.lock();
        let Some(job) = inner.jobs.get_mut(job_id) else {
            return;
        };
        if !job.status.is_active() {
            return;
        }
        if let Some(message) = progress.message.filter(|_| !job.cancel_requested) {
            job.message = message;
        }
        if let Some(value) = progress.current_file {
            job.current_file = value;
        }
        if let Some(value) = progress.total_files {
            job.total_files = value;
        }
        if let Some(value) = progress.processed_files {
            job.processed_files = value;
        }
        if let Some(value) = progress.failed_files {
            job.failed_files = value;
        }
        if let Some(value) = progress.workers {
            job.workers = value;
        }
        if let Some(value) = progress.active_files {
            job.active_files = value;
        }
        if let Some(value) = progress.worker_states {
            job.worker_states = value;
        }
    }

    pub fn get(&self, job_id: &str) -> Option<Job> {
        self.lock().jobs.get(job_id).cloned()
    }

    /// O processamento mais recente desta instância, ativo ou terminado.
    pub fn current(&self) -> Option<Job> {
        let inner = self.lock();
        let job_id = inner.latest.as_ref()?;
        inner.jobs.get(job_id).cloned()
    }

    /// Devolve `false` quando é tarde demais (gravação final ou término).
    pub fn request_stop(&self, job_id: &str) -> Result<bool, JobNotFound> {
        let mut inner = self.lock();
        let job = inner.jobs.get_mut(job_id).ok_or(JobNotFound)?;
        Ok(match job.status {
            JobStatus::Cancelling | JobStatus::Cancelled => true,
            JobStatus::Completed | JobStatus::Failed => false,
            _ if job.phase == Phase::Writing => false,
            JobStatus::Queued | JobStatus::Running => {
                job.cancel_requested = true;
                job.status = JobStatus::Cancelling;
                job.message = STOPPING_MESSAGE.to_string();
                true
            }
        })
    }

    pub fn stop_requested(&self, job_id: &str) -> bool {
        self.lock()
            .jobs
            .get(job_id)
            .is_some_and(|job| job.cancel_requested)
    }

    /// Ponto sem volta. Idempotente; falso quando a parada já foi pedida.
    pub fn begin_commit(&self, job_id: &str) -> bool {
        let mut inner = self.lock();
        match inner.jobs.get_mut(job_id) {
            Some(job) if !job.cancel_requested => {
                job.phase = Phase::Writing;
                true
            }
            _ => false,
        }
    }

    /// Leva o job a um status final. Um pedido de parada aceito sempre vence.
    pub fn finish(&self, job_id: &str, mut outcome: Outcome) {
        let mut inner = self.lock();
        let Some(job) = inner.jobs.get_mut(job_id) else {
            return;
        };
        if !job.status.is_active() {
            return;
        }
        if job.cancel_requested && job.phase != Phase::Writing {
            if let Outcome::Failed { error, .. } = &outcome {
                eprintln!("Erro depois do pedido de interrupção ({job_id}): {error}");
            }
            if !matches!(outcome, Outcome::Cancelled { .. }) {
                outcome = Outcome::Cancelled { message: None };
            }
        }
        match outcome {
            Outcome::Completed { result, message } => {
                job.status = JobStatus::Completed;
                job.result = Some(result);
                job.message = message;
            }
            Outcome::Failed { error, message } => {
                job.status = JobStatus::Failed;
                job.error = Some(error);
                job.message = message;
            }
            Outcome::Cancelled { message } => {
                job.status = JobStatus::Cancelled;
                job.message = message.unwrap_or_else(|| CANCELLED_MESSAGE.to_string());
            }
        }
        job.clear_activity();
    }

    /// Única passagem de `cancelling` para `failed`: a própria parada deu erro.
    pub fn fail_stop(&self, job_id: &str, reason: &str) -> bool {
        let mut inner = self.lock();
        let Some(job) = inner.jobs.get_mut(job_id) else {
            return false;
        };
        if job.status != JobStatus::Cancelling {
            return false;
        }
        eprintln!("Falha ao interromper o processamento {job_id}: {reason}");
        job.status = JobStatus::Failed;
        job.result = None;
        job.error = Some(reason.to_string());
        job.message = STOP_FAILED_MESSAGE.to_string();
        job.clear_activity();
        true
    }

    pub fn app_action(&self) -> Option<SystemAction> {
        self.lock().app_action
    }

    pub fn app_action_error(&self) -> Option<String> {
        self.lock().app_action_error.clone()
    }

    /// Registra Reiniciar ou Encerrar e passa a recusar inícios.
    pub fn block_starts(&self, action: SystemAction) -> Result<Blocked, ActionPending> {
        let mut inner = self.lock();
        if let Some(pending) = inner.app_action {
            if pending != action {
                return Err(ActionPending(pending));
            }
            return Ok(Blocked {
                created: false,
                interrupting_job: inner.app_action_job.clone(),
            });
        }
        let active = inner.active_job_id();
        inner.app_action = Some(action);
        inner.app_action_job = active.clone();
        inner.app_action_error = None;
        Ok(Blocked {
            created: true,
            interrupting_job: active,
        })
    }

    /// Desiste da ação pendente; `reason` explica a falha à página.
    pub fn unblock_starts(&self, reason: Option<String>) {
        let mut inner = self.lock();
        inner.app_action = None;
        inner.app_action_job = None;
        inner.app_action_error = reason;
    }

    /// Retorna quando não há job ativo. Não há prazo máximo.
    pub fn wait_idle(&self) {
        while self.has_active_job() {
            std::thread::sleep(IDLE_POLL);
        }
    }
}
