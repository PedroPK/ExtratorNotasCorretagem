"""Imagem como processamento e rotas antigas sob o gerenciador (BR1.x, BR2.x, BR3.5)."""

import threading
import time
from io import BytesIO
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from PIL import Image

import extratorNotasCorretagem
import webapp

WAIT = 10


class ImageReading:
    """OCR simulado: avisa que começou e espera o teste liberar."""

    def __init__(self):
        self.started = threading.Event()
        self.release = threading.Event()
        self.error = None
        self.lines = ["15/05/2026", "DIVIDENDO VALE3 100 R$ 34,56"]

    def __call__(self, _image):
        self.started.set()
        assert self.release.wait(WAIT)
        if self.error:
            raise self.error
        return [(line, 0.99, [0, 0, 1, 1]) for line in self.lines]


class NotesReading:
    """Leitura de notas simulada, que deixa um parcial para ser apagado."""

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


def _clear_manager():
    with webapp._JOBS_LOCK:
        webapp._PROCESS_JOBS.clear()
    webapp._JOB_MANAGER.unblock_starts(None)


@pytest.fixture
def output(tmp_path, monkeypatch):
    folder = tmp_path / "output"
    folder.mkdir()

    def fake_export(df, formato=None, ticker=None):
        (folder / "dados_extraidos_novo.csv").write_text(df.to_csv(), encoding="utf-8")
        return True

    monkeypatch.setattr(webapp, "OUTPUT_DIR", folder)
    monkeypatch.setattr(webapp, "exportar_dados", fake_export)
    monkeypatch.setattr(extratorNotasCorretagem, "stats_folder", str(tmp_path))
    monkeypatch.setattr("orchestration._jobs_root", lambda: str(tmp_path / "jobs"))
    monkeypatch.delenv("WEBAPP_E2E_DEMO", raising=False)
    _clear_manager()
    yield folder
    _clear_manager()


@pytest.fixture
def ocr(output, monkeypatch):
    fake = ImageReading()
    monkeypatch.setattr(webapp, "_ocr_recognize", fake)
    yield fake
    fake.release.set()


@pytest.fixture
def notes(tmp_path, output, monkeypatch):
    fake = NotesReading(tmp_path / "jobs")
    monkeypatch.setattr("orchestration.analisar_pasta_orquestrada", fake)
    yield fake
    fake.release.set()


@pytest.fixture
def client():
    return TestClient(webapp.app)


def _png():
    buffer = BytesIO()
    Image.new("RGB", (40, 30), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def _post_image(client, route="/api/process-image/start", content=None, name="extrato.png"):
    content = _png() if content is None else content
    return client.post(route, files={"file": (name, content, "image/png")})


def _post_notes(client):
    return client.post(
        "/api/process",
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


def _in_background(call):
    answers = []
    thread = threading.Thread(target=lambda: answers.append(call()), daemon=True)
    thread.start()
    return thread, answers


def _current_job_id():
    return webapp._JOB_MANAGER.current()["job_id"]


def test_stopped_image_reading_discards_the_result(client, ocr):
    started = _post_image(client).json()
    assert started["total_files"] == 1
    assert ocr.started.wait(WAIT)

    stop = client.post(f"/api/process/cancel/{started['job_id']}").json()
    assert (stop["accepted"], stop["status"]) == (True, "cancelling")
    ocr.release.set()
    final = _wait_end(client, started["job_id"])

    assert (final["kind"], final["status"]) == ("image", "cancelled")
    assert final["result"] is None


@pytest.mark.parametrize("route", ["/api/process-image/start", "/api/process-image"])
def test_invalid_image_is_400_and_leaves_nothing_active(client, ocr, route):
    refused = _post_image(client, route, content=b"isto nao e imagem")
    wrong_type = client.post(route, files={"file": ("nota.pdf", b"%PDF", "application/pdf")})

    assert refused.status_code == 400
    assert "Imagem inválida" in refused.json()["detail"]
    assert wrong_type.status_code == 400
    assert not webapp._JOB_MANAGER.has_active_job()


def test_reading_failure_is_reported_apart_from_no_records(client, ocr):
    ocr.error = RuntimeError("modelo ausente")
    ocr.release.set()

    job_id = _post_image(client).json()["job_id"]
    final = _wait_end(client, job_id)
    old_route = _post_image(client, "/api/process-image")

    assert (final["status"], final["error"]) == ("failed", "modelo ausente")
    assert old_route.status_code == 500
    assert "modelo ausente" in old_route.json()["detail"]
    assert not webapp._JOB_MANAGER.has_active_job()


def test_image_without_records_completes_with_zero(client, ocr):
    ocr.lines = ["nada de dividendos aqui"]
    ocr.release.set()

    final = _wait_end(client, _post_image(client).json()["job_id"])

    assert final["status"] == "completed"
    assert final["result"]["records_extracted"] == 0
    assert final["result"]["preview_rows"] == []


@pytest.mark.parametrize("kind", ["image", "notes"])
def test_old_routes_can_be_interrupted(client, ocr, notes, output, kind):
    reading = ocr if kind == "image" else notes
    post = (
        (lambda: _post_image(client, "/api/process-image"))
        if kind == "image"
        else (lambda: _post_notes(client))
    )
    thread, answers = _in_background(post)
    assert reading.started.wait(WAIT)
    job_id = _current_job_id()

    assert client.post(f"/api/process/cancel/{job_id}").json()["accepted"] is True
    reading.release.set()
    thread.join(WAIT)

    assert answers[0].status_code == 200
    assert answers[0].json() == {"job_id": job_id, "status": "cancelled"}
    assert list(output.iterdir()) == []
    if kind == "notes":
        assert not (notes.jobs_root / job_id).exists()


def test_old_notes_route_always_ends_the_job(client, output, monkeypatch):
    def broken(*_args, **_kwargs):
        raise ValueError("PDF ilegível")

    monkeypatch.setattr("orchestration.analisar_pasta_orquestrada", broken)

    answer = _post_notes(client)

    assert answer.status_code == 500
    assert answer.json()["detail"] == "PDF ilegível"
    assert webapp._JOB_MANAGER.current()["status"] == "failed"
    assert not webapp._JOB_MANAGER.has_active_job()


@pytest.mark.parametrize("route", ["/api/process-image/start", "/api/process"])
def test_error_while_cleaning_the_stop_ends_in_failed(client, ocr, notes, monkeypatch, route):
    def explode(*_args):
        raise RuntimeError("limpeza quebrou")

    monkeypatch.setattr(webapp, "_finish_interrupted", explode)
    old = route == "/api/process"
    reading = notes if old else ocr
    thread, answers = _in_background(
        (lambda: _post_notes(client)) if old else (lambda: _post_image(client))
    )
    assert reading.started.wait(WAIT)
    job_id = _current_job_id()

    client.post(f"/api/process/cancel/{job_id}")
    reading.release.set()
    thread.join(WAIT)
    final = _wait_end(client, job_id)

    assert (final["status"], final["error"]) == ("failed", "limpeza quebrou")
    assert answers[0].status_code == (500 if old else 200)


@pytest.mark.parametrize(
    "route", ["/api/process-image/start", "/api/process-image", "/api/process"]
)
def test_a_second_start_is_refused_with_409(client, ocr, route):
    job_id = _post_image(client).json()["job_id"]
    assert ocr.started.wait(WAIT)

    refused = _post_notes(client) if route == "/api/process" else _post_image(client, route)

    assert refused.status_code == 409
    assert refused.json()["job_id"] == job_id
    ocr.release.set()
    _wait_end(client, job_id)


@pytest.mark.parametrize("route", ["/api/process/start", "/api/process/input/start"])
def test_a_worker_that_cannot_start_ends_the_job_as_failed(output, monkeypatch, tmp_path, route):
    class BrokenThread:
        def __init__(self, *_args, **_kwargs):
            pass

        def start(self):
            raise RuntimeError("sem thread")

    upload = tmp_path / "envio"
    folder = tmp_path / "entrada"
    folder.mkdir()
    (folder / "nota.pdf").write_bytes(b"%PDF-1.4")

    def make_upload_folder(**_kwargs):
        upload.mkdir()
        return str(upload)

    monkeypatch.setattr(webapp, "threading", SimpleNamespace(Thread=BrokenThread))
    monkeypatch.setattr(webapp, "tempfile", SimpleNamespace(mkdtemp=make_upload_folder))
    monkeypatch.setattr(webapp, "_resolve_input_folder", lambda: folder)
    client = TestClient(webapp.app, raise_server_exceptions=False)

    files = [("files", ("nota.pdf", b"%PDF-1.4", "application/pdf"))]
    answer = client.post(route, files=files)

    assert answer.status_code == 500
    assert webapp._JOB_MANAGER.current()["status"] == "failed"
    assert not webapp._JOB_MANAGER.has_active_job()
    assert not upload.exists()
    # A pasta de entrada é de quem usa: nunca é apagada.
    assert (folder / "nota.pdf").exists()


def test_demo_image_stays_running_until_the_stop(client, output, monkeypatch):
    monkeypatch.setenv("WEBAPP_E2E_DEMO", "1")

    job_id = _post_image(client, name="e2e_interrupt.png").json()["job_id"]
    time.sleep(0.2)
    running = client.get(f"/api/process/status/{job_id}").json()["status"]
    client.post(f"/api/process/cancel/{job_id}")

    assert running == "running"
    assert _wait_end(client, job_id)["status"] == "cancelled"
