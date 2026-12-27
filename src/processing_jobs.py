"""Gerenciador dos processamentos em memória (contrato C2).

Um lock só protege o sinal de parada, a fase e o status. O ponto sem volta
(``begin_commit``) e o pedido de interrupção (``request_stop``) disputam esse
lock: quem chega primeiro vence.
"""

from __future__ import annotations

import logging
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Iterable

logger = logging.getLogger(__name__)

ACTIVE_STATUSES = frozenset({"queued", "running", "cancelling"})
FINAL_STATUSES = frozenset({"cancelled", "completed", "failed"})

STOPPING_MESSAGE = "Aguarde. Terminando o arquivo em leitura..."
CANCELLED_MESSAGE = "Processamento interrompido. Parciais descartados."
STOP_FAILED_MESSAGE = "Falha ao interromper o processamento."

SYSTEM_ACTIONS = {"reboot": "reiniciando", "shutdown": "encerrando"}
_IDLE_POLL_SECONDS = 0.05

_PROGRESS_FIELDS = frozenset(
    {
        "total_files",
        "processed_files",
        "current_file",
        "message",
        "workers",
        "active_files",
        "worker_states",
    }
)


class JobBusyError(Exception):
    """Já existe um processamento ativo."""

    def __init__(self, job_id: str) -> None:
        super().__init__("Já há um processamento em andamento.")
        self.job_id = job_id


class AppStoppingError(JobBusyError):
    """Há um Reiniciar ou Encerrar pendente; nenhum processamento começa."""

    def __init__(self, action: str, job_id: str | None) -> None:
        Exception.__init__(self, f"A aplicação está {SYSTEM_ACTIONS[action]}.")
        self.job_id = job_id


class ActionPendingError(Exception):
    """Já há a outra ação do sistema pendente."""

    def __init__(self, pending: str) -> None:
        super().__init__(f"A aplicação já está {SYSTEM_ACTIONS[pending]}.")
        self.pending = pending


class JobNotFoundError(Exception):
    """O processamento pedido não existe nesta instância."""


class ProcessingJobManager:
    """Único dono das mudanças de estado dos processamentos."""

    def __init__(
        self,
        jobs: dict[str, dict[str, Any]] | None = None,
        lock: threading.Lock | None = None,
    ) -> None:
        self._jobs = jobs if jobs is not None else {}
        self._lock = lock if lock is not None else threading.Lock()
        self._app_action: str | None = None
        self._app_action_job: str | None = None
        self._app_action_error: str | None = None

    def _active_job_id(self) -> str | None:
        for job_id, job in self._jobs.items():
            if job.get("status") in ACTIVE_STATUSES:
                return job_id
        return None

    def has_active_job(self) -> bool:
        with self._lock:
            return self._active_job_id() is not None

    def start(self, kind: str, total_files: int, message: str = "Fila criada.") -> str:
        with self._lock:
            active = self._active_job_id()
            if self._app_action is not None:
                raise AppStoppingError(self._app_action, active)
            if active is not None:
                raise JobBusyError(active)
            job_id = uuid.uuid4().hex
            self._jobs[job_id] = {
                "job_id": job_id,
                "kind": kind,
                "status": "queued",
                "phase": "processing",
                "cancel_requested": False,
                "message": message,
                "started_at": None,
                "total_files": total_files,
                "processed_files": 0,
                "current_file": "",
                "workers": 0,
                "active_files": [],
                "worker_states": [],
                "result": None,
                "error": None,
            }
            return job_id

    def mark_running(self, job_id: str, message: str = "Iniciando processamento...") -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.get("status") != "queued":
                return False
            job.update(status="running", message=message, started_at=time.time())
            return True

    def update_progress(self, job_id: str, **changes: Any) -> None:
        unknown = set(changes) - _PROGRESS_FIELDS
        if unknown:
            raise ValueError(f"Campos que não são de progresso: {sorted(unknown)}")
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.get("status") in FINAL_STATUSES:
                return
            if job.get("cancel_requested"):
                changes.pop("message", None)
            job.update(changes)

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def request_stop(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                raise JobNotFoundError(job_id)
            status = job.get("status")
            if status in ("cancelling", "cancelled"):
                return True
            if status in FINAL_STATUSES or job.get("phase") == "writing":
                return False
            job.update(cancel_requested=True, status="cancelling", message=STOPPING_MESSAGE)
            return True

    def stop_requested(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            return bool(job and job.get("cancel_requested"))

    def begin_commit(self, job_id: str) -> bool:
        """Ponto sem volta. Idempotente; falso quando a parada já foi pedida."""
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.get("cancel_requested"):
                return False
            job["phase"] = "writing"
            return True

    def finish(
        self,
        job_id: str,
        status: str,
        result: dict[str, Any] | None = None,
        error: str | None = None,
        message: str | None = None,
    ) -> None:
        if status not in FINAL_STATUSES:
            raise ValueError(f"Status final inválido: {status}")
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.get("status") in FINAL_STATUSES:
                return
            if job.get("cancel_requested") and job.get("phase") != "writing":
                if error:
                    logger.error("Erro depois do pedido de interrupção (%s): %s", job_id, error)
                if status != "cancelled":
                    message = None
                status = "cancelled"
            if status == "cancelled":
                result, error = None, None
                message = message or CANCELLED_MESSAGE
            job.update(
                status=status,
                result=result,
                error=error,
                message=message or job.get("message"),
                current_file="",
                workers=0,
                active_files=[],
                worker_states=[],
            )

    def fail_stop(self, job_id: str, reason: str) -> bool:
        """Única passagem de cancelling para failed: a própria parada deu erro."""
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.get("status") != "cancelling":
                return False
            logger.error("Falha ao interromper o processamento %s: %s", job_id, reason)
            job.update(
                status="failed",
                result=None,
                error=reason,
                message=STOP_FAILED_MESSAGE,
                current_file="",
                workers=0,
                active_files=[],
                worker_states=[],
            )
            return True

    def current(self) -> dict[str, Any] | None:
        """O processamento mais recente desta instância, ativo ou terminado."""
        with self._lock:
            if not self._jobs:
                return None
            job_id = next(reversed(self._jobs))
            return {**self._jobs[job_id], "job_id": job_id}

    @property
    def app_action(self) -> str | None:
        with self._lock:
            return self._app_action

    @property
    def app_action_error(self) -> str | None:
        with self._lock:
            return self._app_action_error

    def block_starts(self, action: str) -> tuple[bool, str | None]:
        """Registra Reiniciar ou Encerrar e passa a recusar inícios.

        Devolve (pedido novo, job que a ação vai interromper). Repetir a mesma
        ação devolve a resposta da primeira; a outra ação é recusada.
        """
        if action not in SYSTEM_ACTIONS:
            raise ValueError(f"Ação inválida: {action}")
        with self._lock:
            if self._app_action is not None:
                if self._app_action != action:
                    raise ActionPendingError(self._app_action)
                return False, self._app_action_job
            self._app_action = action
            self._app_action_job = self._active_job_id()
            self._app_action_error = None
            return True, self._app_action_job

    def unblock_starts(self, reason: str | None = None) -> None:
        """Desiste da ação pendente; reason explica a falha à página."""
        with self._lock:
            self._app_action = None
            self._app_action_job = None
            self._app_action_error = reason

    def wait_idle(self) -> None:
        """Retorna quando não há job ativo. Não há prazo máximo."""
        while self.has_active_job():
            time.sleep(_IDLE_POLL_SECONDS)


def discard_folders(folders: Iterable[Path]) -> list[str]:
    """Apaga as pastas criadas por um job e devolve os caminhos que sobraram.

    Pasta que não existe não é falha.
    """
    leftovers: list[str] = []
    for folder in folders:
        try:
            shutil.rmtree(folder)
        except FileNotFoundError:
            pass
        except OSError as exc:
            logger.error("Não foi possível apagar %s: %s", folder, exc)
        if Path(folder).exists():
            leftovers.append(str(folder))
    return leftovers
