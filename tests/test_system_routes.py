"""Reiniciar e Encerrar: parar e só depois agir (BR3.2 a BR3.6, BR3.8).

Nada aqui reinicia nem encerra de verdade: o processo auxiliar, o desligamento e
os.kill são sempre simulados.
"""

import threading
import time

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import extratorNotasCorretagem
import processing_jobs
import webapp

WAIT = 10


class Reading:
    def __init__(self, jobs_root):
        self.jobs_root = jobs_root
        self.started = threading.Event()
        self.release = threading.Event()
        self.folders = []

    def __call__(self, path, job_id=None, **_controls):
        parts = self.jobs_root / job_id / "parts"
        parts.mkdir(parents=True)
        self.folders = [path, str(self.jobs_root / job_id)]
        self.started.set()
        assert self.release.wait(WAIT)
        return pd.DataFrame({"Data": ["10/05/2026"], "Ticker": ["VALE3"]})


class System:
    """Registra o que o servidor faria, sem fazer."""

    def __init__(self):
        self.calls = []
        self.spawn_error = None

    def spawn(self, _delay, _command, port):
        if self.spawn_error:
            raise self.spawn_error
        self.calls.append(("spawn", port))

    def shutdown(self, delay_seconds=0.8):
        status = (webapp._JOB_MANAGER.current() or {}).get("status")
        self.calls.append(("shutdown", status))


def _join_system_action():
    for thread in threading.enumerate():
        if thread.name == "system-action":
            thread.join(WAIT)
            assert not thread.is_alive()


def _clear_manager():
    with webapp._JOBS_LOCK:
        webapp._PROCESS_JOBS.clear()
    webapp._JOB_MANAGER.unblock_starts(None)


@pytest.fixture
def system(tmp_path, monkeypatch):
    fake = System()

    def no_kill(*_args):
        raise AssertionError("os.kill não pode ser chamado nos testes")

    monkeypatch.setattr(webapp.os, "kill", no_kill)
    monkeypatch.setattr(webapp, "_spawn_restart_helper", fake.spawn)
    monkeypatch.setattr(webapp, "_schedule_server_shutdown", fake.shutdown)
    monkeypatch.setattr(webapp.sys, "argv", ["src/webapp.py"])
    webapp.app.state.allow_shutdown = True
    _clear_manager()
    yield fake
    # Encerra o que sobrou antes de desfazer as simulações.
    _clear_manager()
    _join_system_action()
    webapp.app.state.allow_shutdown = False


@pytest.fixture
def reading(tmp_path, system, monkeypatch):
    fake = Reading(tmp_path / "jobs")
    output = tmp_path / "output"
    output.mkdir()

    def fake_export(df, formato=None, ticker=None):
        (output / "dados_extraidos_novo.csv").write_text(df.to_csv(), encoding="utf-8")
        return True

    monkeypatch.setattr(webapp, "OUTPUT_DIR", output)
    monkeypatch.setattr(webapp, "exportar_dados", fake_export)
    monkeypatch.setattr(extratorNotasCorretagem, "stats_folder", str(tmp_path))
    monkeypatch.setattr("orchestration._jobs_root", lambda: str(tmp_path / "jobs"))
    monkeypatch.setattr("orchestration.analisar_pasta_orquestrada", fake)
    monkeypatch.delenv("WEBAPP_E2E_DEMO", raising=False)
    yield fake
    fake.release.set()


@pytest.fixture
def client():
    return TestClient(webapp.app)


def _start(client):
    return client.post(
        "/api/process/start",
        files=[("files", ("nota.pdf", b"%PDF-1.4", "application/pdf"))],
        data={"orchestration": "true", "output_format": "csv"},
    )


def _running_job(client, reading):
    job_id = _start(client).json()["job_id"]
    assert reading.started.wait(WAIT)
    return job_id


def _current(client):
    return client.get("/api/process/current").json()


def _wait_current(client, condition):
    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        payload = _current(client)
        if condition(payload):
            return payload
        time.sleep(0.01)
    raise AssertionError("o estado esperado não chegou")


@pytest.mark.parametrize("action", ["reboot", "shutdown"])
def test_action_stops_the_job_first_and_acts_after(client, reading, system, action):
    assert _current(client) == {"job": None, "app_action": None, "app_action_error": None}
    job_id = _running_job(client, reading)

    answer = client.post(f"/api/system/{action}")

    assert answer.status_code == 200
    assert answer.json()["interrupting_job"] == job_id
    current = _current(client)
    assert (current["app_action"], current["job"]["status"]) == (action, "cancelling")
    refused = _start(client)
    assert (refused.status_code, refused.json()["job_id"]) == (409, job_id)
    assert system.calls == []

    reading.release.set()
    _join_system_action()

    assert _current(client)["job"]["status"] == "cancelled"
    expected = ("spawn", 8010) if action == "reboot" else ("shutdown", "cancelled")
    assert system.calls[0] == expected
    assert system.calls[-1] == ("shutdown", "cancelled")


def test_without_a_job_the_action_happens_at_once(client, system):
    answer = client.post("/api/system/shutdown")
    _join_system_action()

    assert answer.json()["interrupting_job"] is None
    assert system.calls == [("shutdown", None)]
    refused = _start(client)
    assert refused.status_code == 409
    assert "job_id" not in refused.json()
    assert "encerrando" in refused.json()["detail"]


def test_a_job_that_is_writing_finishes_before_the_action(
    client, reading, system, monkeypatch, tmp_path
):
    exporting = threading.Event()
    finish_export = threading.Event()

    def slow_export(df, formato=None, ticker=None):
        exporting.set()
        assert finish_export.wait(WAIT)
        (tmp_path / "output" / "dados_extraidos_novo.csv").write_text("novo", encoding="utf-8")
        return True

    monkeypatch.setattr(webapp, "exportar_dados", slow_export)
    reading.release.set()
    job_id = _start(client).json()["job_id"]
    assert exporting.wait(WAIT)

    answer = client.post("/api/system/shutdown")
    calls_while_writing = list(system.calls)
    status_while_writing = _current(client)["job"]["status"]
    finish_export.set()
    _join_system_action()

    assert answer.json()["interrupting_job"] == job_id
    assert (status_while_writing, calls_while_writing) == ("running", [])
    assert system.calls == [("shutdown", "completed")]


def test_leftover_files_do_not_hold_the_action(client, reading, system, monkeypatch):
    def refuse(folder, *_args, **_kwargs):
        raise PermissionError(f"sem permissão: {folder}")

    _running_job(client, reading)
    with monkeypatch.context() as patch:
        patch.setattr(processing_jobs.shutil, "rmtree", refuse)
        client.post("/api/system/shutdown")
        reading.release.set()
        _join_system_action()

    assert "Não foi possível apagar" in _current(client)["job"]["message"]
    assert system.calls == [("shutdown", "cancelled")]


@pytest.mark.parametrize("phase", ["stop", "writing"])
def test_a_failed_job_cancels_the_action(client, reading, system, monkeypatch, phase):
    def explode(*_args, **_kwargs):
        raise RuntimeError("quebrou")

    if phase == "stop":
        monkeypatch.setattr(webapp, "_finish_interrupted", explode)
        _running_job(client, reading)
        client.post("/api/system/shutdown")
        reading.release.set()
    else:
        exporting = threading.Event()
        fail_export = threading.Event()

        def slow_failure(*_args, **_kwargs):
            exporting.set()
            assert fail_export.wait(WAIT)
            explode()

        monkeypatch.setattr(webapp, "exportar_dados", slow_failure)
        reading.release.set()
        _start(client)
        assert exporting.wait(WAIT)
        client.post("/api/system/shutdown")
        fail_export.set()
    _join_system_action()

    current = _wait_current(client, lambda payload: payload["app_action"] is None)

    assert current["job"]["status"] == "failed"
    assert current["app_action_error"] == "quebrou"
    assert system.calls == []
    monkeypatch.setattr(webapp, "exportar_dados", lambda *_args: True)
    assert _start(client).status_code == 200


def test_reboot_without_the_helper_process_does_not_act(client, system):
    system.spawn_error = OSError("sem processo auxiliar")

    assert client.post("/api/system/reboot").status_code == 200
    _join_system_action()

    current = _current(client)
    assert current["app_action"] is None
    assert current["app_action_error"] == "sem processo auxiliar"
    assert system.calls == []


def test_second_action(client, reading, system):
    job_id = _running_job(client, reading)
    first = client.post("/api/system/reboot").json()

    again = client.post("/api/system/reboot")
    other = client.post("/api/system/shutdown")

    assert (again.status_code, again.json()) == (200, first)
    assert first["interrupting_job"] == job_id
    assert other.status_code == 409
    assert "reiniciando" in other.json()["detail"]
    reading.release.set()
    _join_system_action()
    assert [name for name, _ in system.calls] == ["spawn", "shutdown"]


def test_request_that_cannot_be_registered_is_released(client, system, monkeypatch):
    def broken(_job_id):
        raise RuntimeError("estado inconsistente")

    with webapp._JOBS_LOCK:
        webapp._PROCESS_JOBS["job"] = {"status": "running"}
    monkeypatch.setattr(webapp._JOB_MANAGER, "request_stop", broken)

    answer = client.post("/api/system/shutdown")

    assert answer.status_code == 500
    assert _current(client)["app_action"] is None
    assert system.calls == []


def test_server_and_restart_helper_use_the_same_port(monkeypatch):
    monkeypatch.setattr(webapp.sys, "argv", ["src/webapp.py"])
    assert webapp._configured_port() == webapp._DEFAULT_PORT == 8010
    monkeypatch.setattr(webapp.sys, "argv", ["src/webapp.py", "--port=9001"])
    assert webapp._configured_port() == 9001
