"""Testes das rotas de interrupção, com a leitura simulada (BR2.3, BR2.4, BR3.x)."""

import threading
import time
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import extratorNotasCorretagem
import processing_jobs
import webapp

extrator = extratorNotasCorretagem
WAIT = 10


class Reading:
    """Leitura simulada: grava um parcial e espera o teste liberar."""

    def __init__(self, jobs_root):
        self.jobs_root = jobs_root
        self.started = threading.Event()
        self.release = threading.Event()
        self.folders = []
        self.error = None

    def __call__(self, path, job_id=None, **_controls):
        parts = self.jobs_root / job_id / "parts"
        parts.mkdir(parents=True)
        (parts / "0000.json").write_text("{}", encoding="utf-8")
        self.folders = [Path(path), self.jobs_root / job_id]
        self.started.set()
        assert self.release.wait(WAIT)
        if self.error:
            raise self.error
        return pd.DataFrame({"Data": ["10/05/2026"], "Ticker": ["VALE3"]})


@pytest.fixture
def output(tmp_path):
    folder = tmp_path / "output"
    folder.mkdir()
    (folder / "dados_extraidos_anterior.csv").write_text("anterior", encoding="utf-8")
    return folder


@pytest.fixture
def reading(tmp_path, output, monkeypatch):
    fake = Reading(tmp_path / "jobs")

    def fake_export(df, formato=None, ticker=None):
        (output / "dados_extraidos_novo.csv").write_text(df.to_csv(), encoding="utf-8")
        return True

    monkeypatch.setattr(webapp, "OUTPUT_DIR", output)
    monkeypatch.setattr(extrator, "stats_folder", str(tmp_path))
    monkeypatch.setattr("orchestration._jobs_root", lambda: str(tmp_path / "jobs"))
    monkeypatch.setattr("orchestration.analisar_pasta_orquestrada", fake)
    monkeypatch.setattr(webapp, "exportar_dados", fake_export)
    monkeypatch.delenv("WEBAPP_E2E_DEMO", raising=False)
    with webapp._JOBS_LOCK:
        webapp._PROCESS_JOBS.clear()
    yield fake
    fake.release.set()
    with webapp._JOBS_LOCK:
        webapp._PROCESS_JOBS.clear()


@pytest.fixture
def client():
    return TestClient(webapp.app)


def _start(client):
    return client.post(
        "/api/process/start",
        files=[("files", ("nota.pdf", b"%PDF-1.4", "application/pdf"))],
        data={"orchestration": "true", "output_format": "csv"},
    )


def _wait_end(client, job_id):
    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        payload = client.get(f"/api/process/status/{job_id}").json()
        if payload["status"] in {"completed", "failed", "cancelled"}:
            return payload
        time.sleep(0.01)
    raise AssertionError("o processamento não terminou")


def _exports(output):
    return sorted(path.name for path in output.iterdir())


def test_stopped_job_exports_nothing_and_removes_its_files(client, reading, output):
    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)

    stop = client.post(f"/api/process/cancel/{job_id}").json()
    assert (stop["accepted"], stop["status"]) == (True, "cancelling")
    reading.release.set()
    final = _wait_end(client, job_id)

    assert final["status"] == "cancelled"
    assert final["result"] is None
    assert (final["kind"], final["phase"]) == ("notes", "processing")
    assert final["message"] == processing_jobs.CANCELLED_MESSAGE
    assert not any(folder.exists() for folder in reading.folders)
    assert _exports(output) == ["dados_extraidos_anterior.csv"]
    assert (output / "dados_extraidos_anterior.csv").read_text(encoding="utf-8") == "anterior"


def test_read_failure_after_the_stop_is_cancelled_and_cleaned(client, reading):
    reading.error = OSError("PDF ilegível")
    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)

    client.post(f"/api/process/cancel/{job_id}")
    reading.release.set()
    final = _wait_end(client, job_id)

    assert final["status"] == "cancelled"
    assert final["error"] is None
    assert not any(folder.exists() for folder in reading.folders)


def test_leftover_is_reported_with_its_path(client, reading, monkeypatch):
    def refuse(folder, *_args, **_kwargs):
        raise PermissionError(f"sem permissão: {folder}")

    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)
    client.post(f"/api/process/cancel/{job_id}")
    with monkeypatch.context() as patch:
        patch.setattr(processing_jobs.shutil, "rmtree", refuse)
        reading.release.set()
        final = _wait_end(client, job_id)

    assert final["status"] == "cancelled"
    assert final["message"].startswith("Interrompido. Não foi possível apagar: ")
    assert str(reading.folders[1]) in final["message"]


def test_stop_during_export_is_too_late(client, reading, monkeypatch, output):
    exporting = threading.Event()
    finish_export = threading.Event()

    def slow_export(df, formato=None, ticker=None):
        exporting.set()
        assert finish_export.wait(WAIT)
        (output / "dados_extraidos_novo.csv").write_text("novo", encoding="utf-8")
        return True

    monkeypatch.setattr(webapp, "exportar_dados", slow_export)
    reading.release.set()
    job_id = _start(client).json()["job_id"]
    assert exporting.wait(WAIT)

    stop = client.post(f"/api/process/cancel/{job_id}").json()
    finish_export.set()
    final = _wait_end(client, job_id)

    assert (stop["accepted"], stop["status"]) == (False, "running")
    assert final["status"] == "completed"
    assert final["result"]["filename"] == "dados_extraidos_novo.csv"


def test_a_new_job_completes_after_a_stop(client, reading):
    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)
    client.post(f"/api/process/cancel/{job_id}")
    reading.release.set()
    _wait_end(client, job_id)

    again = _start(client)

    assert again.status_code == 200
    assert _wait_end(client, again.json()["job_id"])["status"] == "completed"


@pytest.mark.parametrize("route", ["/api/process/start", "/api/process/input/start"])
def test_second_start_is_refused_with_409(client, reading, monkeypatch, tmp_path, route):
    folder = tmp_path / "entrada"
    folder.mkdir()
    (folder / "nota.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(webapp, "_resolve_input_folder", lambda: folder)
    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)

    files = [("files", ("b.pdf", b"%PDF-1.4", "application/pdf"))]
    refused = client.post(route, files=files)

    assert refused.status_code == 409
    assert refused.json()["job_id"] == job_id
    reading.release.set()
    _wait_end(client, job_id)


def test_stop_of_unknown_job_is_404(client, reading):
    assert client.post("/api/process/cancel/desconhecido").status_code == 404


def test_stopped_input_folder_job_keeps_the_input_folder(client, reading, monkeypatch, tmp_path):
    folder = tmp_path / "entrada"
    folder.mkdir()
    (folder / "nota.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(webapp, "_resolve_input_folder", lambda: folder)
    started = client.post("/api/process/input/start", data={"orchestration": "true"})
    job_id = started.json()["job_id"]
    assert reading.started.wait(WAIT)

    client.post(f"/api/process/cancel/{job_id}")
    reading.release.set()

    assert _wait_end(client, job_id)["status"] == "cancelled"
    assert (folder / "nota.pdf").exists()
    assert not reading.folders[1].exists()


def test_missing_partials_folder_is_not_a_leftover(client, reading, monkeypatch):
    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)
    processing_jobs.shutil.rmtree(reading.folders[1])
    client.post(f"/api/process/cancel/{job_id}")
    reading.release.set()

    assert _wait_end(client, job_id)["message"] == processing_jobs.CANCELLED_MESSAGE


def test_stop_between_read_failure_and_finish_still_cleans(client, reading, monkeypatch):
    reading.error = OSError("PDF ilegível")
    original = webapp._JOB_MANAGER.begin_commit
    accepted = []

    def stop_then_commit(job_id):
        accepted.append(webapp._JOB_MANAGER.request_stop(job_id))
        return original(job_id)

    monkeypatch.setattr(webapp._JOB_MANAGER, "begin_commit", stop_then_commit)
    reading.release.set()
    job_id = _start(client).json()["job_id"]
    final = _wait_end(client, job_id)

    assert accepted[0] is True
    assert final["status"] == "cancelled"
    assert not any(folder.exists() for folder in reading.folders)
