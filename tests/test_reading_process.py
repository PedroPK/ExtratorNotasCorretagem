"""Leitura em processo leitor: parada no meio de um arquivo, sem PDFs reais.

As leituras presas vêm de tests/hung_readers.py e rodam em processos de verdade.
"""

import logging
import multiprocessing
import signal
import sys
import threading
import time
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import extratorNotasCorretagem
import ocr_reading
import reading_process
import webapp
from tests import hung_readers

WAIT = 60
STOP_LIMIT = 3.0


def never():
    return False


@pytest.fixture(autouse=True)
def leitor(monkeypatch):
    """Religa o leitor (o conftest o desliga) e não deixa processo para trás."""
    monkeypatch.setattr(reading_process, "enabled", True)
    pool = reading_process.ReaderPool()
    monkeypatch.setattr(reading_process, "readers", pool)
    yield pool
    processes = pool.processes()
    pool.close_all()
    for process in processes:
        process.join(5)
        assert not process.is_alive()


@pytest.fixture
def probe(monkeypatch):
    fake = hung_readers.Probe()
    monkeypatch.setenv(hung_readers.ADDRESS_VARIABLE, fake.address)
    yield fake
    fake.close()


@pytest.fixture
def app(tmp_path, monkeypatch):
    """A aplicação com saída, estatísticas, parciais e envios numa pasta temporária."""
    output = tmp_path / "output"
    stats = tmp_path / "stats"
    uploads = tmp_path / "envios"
    for folder in (output, stats, uploads):
        folder.mkdir()
    monkeypatch.setattr(webapp, "OUTPUT_DIR", output)
    monkeypatch.setattr(extratorNotasCorretagem, "stats_folder", str(stats))
    monkeypatch.setattr(extratorNotasCorretagem, "stop_processing", False)
    monkeypatch.setattr("orchestration._jobs_root", lambda: str(tmp_path / "jobs"))
    monkeypatch.setattr(webapp.tempfile, "tempdir", str(uploads))
    monkeypatch.delenv("WEBAPP_E2E_DEMO", raising=False)

    def clear():
        with webapp._JOBS_LOCK:
            webapp._PROCESS_JOBS.clear()
        webapp._JOB_MANAGER.unblock_starts(None)

    clear()
    yield TestClient(webapp.app), tmp_path
    clear()


def _start_notes(client, parallel):
    files = [("files", (name, b"%PDF-1.4", "application/pdf")) for name in ("a.pdf", "b.pdf")]
    data = {"orchestration": str(parallel).lower(), "output_format": "csv"}
    return client.post("/api/process/start", files=files, data=data).json()["job_id"]


def _start_image(client):
    buffer = BytesIO()
    Image.new("RGB", (40, 30), "white").save(buffer, format="PNG")
    files = {"file": ("extrato.png", buffer.getvalue(), "image/png")}
    return client.post("/api/process-image/start", files=files).json()["job_id"]


def _wait_end(client, job_id):
    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        payload = client.get(f"/api/process/status/{job_id}").json()
        if payload["status"] in {"completed", "failed", "cancelled"}:
            return payload
        time.sleep(0.02)
    raise AssertionError("o processamento não terminou")


def _nothing_left(root: Path):
    assert list((root / "output").iterdir()) == []
    assert list((root / "stats").iterdir()) == []
    assert list((root / "envios").iterdir()) == []
    assert not (root / "jobs").exists() or list((root / "jobs").iterdir()) == []


@pytest.mark.parametrize("parallel", [False, True])
def test_stop_kills_the_note_reading_in_the_middle(app, probe, leitor, monkeypatch, parallel):
    client, root = app
    with monkeypatch.context() as patch:
        patch.setattr(extratorNotasCorretagem, "ler_tarefa", hung_readers.read_note)
        job_id = _start_notes(client, parallel)
        for _ in range(2 if parallel else 1):
            probe.wait_reading()

        stopped_at = time.monotonic()
        assert client.post(f"/api/process/cancel/{job_id}").json()["accepted"] is True
        final = _wait_end(client, job_id)

        assert time.monotonic() - stopped_at < STOP_LIMIT
        assert final["status"] == "cancelled"
        probe.assert_gone()
        assert len(probe.connections) == (2 if parallel else 1)
        assert leitor.processes() == []
        _nothing_left(root)

    # A leitura de verdade volta a funcionar depois da parada (arquivos inválidos).
    again = _wait_end(client, _start_notes(client, parallel))
    assert again["status"] == "completed"


def test_stop_kills_the_image_reading_in_the_middle(app, probe, leitor, monkeypatch):
    client, root = app
    monkeypatch.setattr(ocr_reading, "ler_imagem", hung_readers.read_image)
    job_id = _start_image(client)
    probe.wait_reading()

    stopped_at = time.monotonic()
    client.post(f"/api/process/cancel/{job_id}")
    final = _wait_end(client, job_id)

    assert time.monotonic() - stopped_at < STOP_LIMIT
    assert (final["status"], final["result"]) == ("cancelled", None)
    probe.assert_gone()
    assert leitor.processes() == []
    _nothing_left(root)


@pytest.mark.parametrize("action", ["reboot", "shutdown"])
def test_reboot_and_shutdown_kill_the_reading_before_acting(app, probe, monkeypatch, action):
    client, root = app
    acted = threading.Event()
    monkeypatch.setattr(extratorNotasCorretagem, "ler_tarefa", hung_readers.read_note)
    monkeypatch.setattr(webapp, "_schedule_server_reboot", acted.set)
    monkeypatch.setattr(webapp, "_schedule_server_shutdown", acted.set)
    job_id = _start_notes(client, False)
    probe.wait_reading()

    webapp.app.state.allow_shutdown = True
    try:
        client.post(f"/api/system/{action}")
    finally:
        webapp.app.state.allow_shutdown = False

    assert acted.wait(STOP_LIMIT)
    probe.assert_gone()
    assert _wait_end(client, job_id)["status"] == "cancelled"
    _nothing_left(root)


def test_reading_that_cannot_be_killed_is_reported_as_a_failure(app, probe, monkeypatch):
    client, _root = app
    original = reading_process._Reader.kill
    survivors = []

    def refuse(reader):
        survivors.append(reader)
        return False

    monkeypatch.setattr(reading_process._Reader, "kill", refuse)
    monkeypatch.setattr(extratorNotasCorretagem, "ler_tarefa", hung_readers.read_note)
    job_id = _start_notes(client, False)
    probe.wait_reading()
    try:
        client.post(f"/api/process/cancel/{job_id}")
        final = _wait_end(client, job_id)
    finally:
        monkeypatch.setattr(reading_process._Reader, "kill", original)

    assert final["status"] == "failed"
    assert final["error"] == reading_process.STUCK_MESSAGE
    assert reading_process.readers.stuck()
    original(survivors[0])
    assert not reading_process.readers.stuck()


def test_the_reader_process_is_reused_and_forwards_its_log(leitor, caplog):
    with caplog.at_level(logging.WARNING):
        first = leitor.run(hung_readers.speak, ("do leitor",), never)
        second = leitor.run(hung_readers.speak, ("de novo",), never)

    assert first == second
    assert ["do leitor", "de novo"] == [r.message for r in caplog.records if "leitor" in r.name]


def test_reader_failures_reach_the_caller(leitor):
    with pytest.raises(reading_process.ReadingError, match="PDF quebrado"):
        leitor.run(hung_readers.fail, ("PDF quebrado",), never)
    with pytest.raises(reading_process.ReadingError, match="forma inesperada"):
        leitor.run(hung_readers.die, (3,), never)
    with pytest.raises(reading_process.ReadingInterruptedError):
        leitor.run(hung_readers.speak, ("não roda",), lambda: True)


def test_an_idle_reader_that_died_is_replaced(leitor):
    first = leitor.run(hung_readers.speak, ("um",), never)
    for process in leitor.processes():
        process.kill()
        process.join(5)

    assert leitor.run(hung_readers.speak, ("dois",), never) != first


def test_close_all_also_kills_a_busy_reader(leitor, probe):
    failures = []

    def read():
        try:
            leitor.run(hung_readers.read_note, (None,), never)
        except reading_process.ReadingError as exc:
            failures.append(exc)

    thread = threading.Thread(target=read, daemon=True)
    thread.start()
    probe.wait_reading()

    leitor.close_all()
    thread.join(WAIT)

    probe.assert_gone()
    assert len(failures) == 1


def test_an_uninterrupted_read_in_the_reader_matches_the_local_one(tmp_path, leitor):
    path = tmp_path / "nota.pdf"
    Image.new("RGB", (60, 40), "white").save(path, format="PDF")
    task = {"type": "file", "path": str(path), "_name": "nota.pdf"}

    local_data, local_metrics = extratorNotasCorretagem.ler_tarefa(task)
    data, metrics = extratorNotasCorretagem.ler_tarefa_interrompivel(task, never)

    assert data == local_data
    assert [m["page_count"] for m in metrics] == [m["page_count"] for m in local_metrics] == [1]
    assert len(leitor.processes()) == 1


def test_the_image_reading_keeps_the_text_and_position_of_each_line(monkeypatch):
    """O mesmo OCR no leitor, com o motor simulado nos dois formatos de saída."""

    class Output:
        txts = ("  VALE3 ", "   ")
        scores = (0.9, 0.9)
        boxes = ([(4, 3), (20, 3), (20, 9), (4, 9)],) * 2

    buffer = BytesIO()
    Image.new("RGB", (40, 30), "white").save(buffer, format="PNG")
    expected = [("VALE3", 0.9, pytest.approx([0.1, 0.7, 0.4, 0.2]))]

    monkeypatch.setattr(ocr_reading, "_OCR_ENGINE", lambda _png: Output())
    assert ocr_reading.ler_imagem(buffer.getvalue()) == expected

    old = ([[Output.boxes[0], "VALE3", 0.9], []], None)
    monkeypatch.setattr(ocr_reading, "_OCR_ENGINE", lambda _png: old)
    assert ocr_reading.ler_imagem(buffer.getvalue()) == expected

    for empty in (None, object()):
        monkeypatch.setattr(ocr_reading, "_OCR_ENGINE", lambda _png, value=empty: value)
        assert ocr_reading.ler_imagem(buffer.getvalue()) == []


def test_the_ocr_engine_is_loaded_once(monkeypatch):
    loaded = []
    fake = SimpleNamespace(RapidOCR=lambda params: loaded.append(params) or "motor")
    monkeypatch.setitem(sys.modules, "rapidocr", fake)
    monkeypatch.setattr(ocr_reading, "_OCR_ENGINE", None)

    assert ocr_reading._get_ocr_engine() == ocr_reading._get_ocr_engine() == "motor"
    assert loaded == [{"Rec.lang_type": "pt"}]


def test_reader_loop_answers_each_request_until_the_application_leaves():
    """O laço do leitor, rodado aqui mesmo com as duas pontas da conexão."""
    mine, theirs = multiprocessing.Pipe()
    mine.send((hung_readers.speak, ("no laço",)))
    mine.send((hung_readers.fail, ("quebrou",)))
    answers = []

    def collect():
        while len(answers) < 4:
            answers.append(mine.recv())
        mine.close()

    collector = threading.Thread(target=collect, daemon=True)
    collector.start()
    root = logging.getLogger()
    handlers, level = root.handlers, root.level
    interrupt = signal.getsignal(signal.SIGINT)
    try:
        reading_process._serve(theirs, logging.WARNING)
    finally:
        root.handlers, root.level = handlers, level
        signal.signal(signal.SIGINT, interrupt)
    collector.join(WAIT)

    assert [answer[0] for answer in answers] == ["ready", "log", "ok", "error"]
    assert answers[3] == ("error", "quebrou")
