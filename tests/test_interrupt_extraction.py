"""Testes da leitura interrompida, com processar_pdf simulado (BR2.1, BR2.2, BR4.5)."""

import threading

import pytest

import extratorNotasCorretagem
from orchestration import analisar_pasta_orquestrada
from processing_jobs import ProcessingJobManager

extrator = extratorNotasCorretagem
WAIT = 10


@pytest.fixture
def folder(tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    for index in range(6):
        (pasta / f"nota_{index}.pdf").write_bytes(b"%PDF-1.4\n")
    return pasta


@pytest.fixture
def written(tmp_path, monkeypatch):
    """Registra as estatísticas gravadas e isola a pasta de parciais."""
    stats = []

    def fake_write(data):
        stats.append(data["status"])
        return str(tmp_path / "stats.json")

    monkeypatch.setattr(extrator, "_write_execution_stats", fake_write)
    monkeypatch.setattr(extrator, "stop_processing", False)
    monkeypatch.setattr("orchestration._jobs_root", lambda: str(tmp_path / "jobs"))
    return stats


@pytest.fixture
def job():
    manager = ProcessingJobManager()
    job_id = manager.start("notes", 6)
    manager.mark_running(job_id)
    return manager, job_id


def _controls(job):
    manager, job_id = job
    return {
        "should_stop": lambda: manager.stop_requested(job_id),
        "begin_commit": lambda: manager.begin_commit(job_id),
    }


def test_sequential_starts_no_new_file_after_the_stop(folder, written, job, monkeypatch):
    manager, job_id = job
    started = []

    def fake_read(source, **_kwargs):
        started.append(source)
        manager.request_stop(job_id)
        return [{"Data": "10/05/2026", "Ticker": "VALE3"}]

    monkeypatch.setattr(extrator, "processar_pdf", fake_read)

    df = extrator.analisar_pasta_ou_zip(str(folder), **_controls(job))

    assert len(started) == 1
    assert df.empty
    assert written == []


def test_parallel_starts_no_new_file_after_the_stop(folder, written, job, monkeypatch):
    manager, job_id = job
    started = []
    both_reading = threading.Barrier(3)
    release = threading.Event()

    def fake_read(source, **_kwargs):
        started.append(source)
        both_reading.wait(WAIT)
        assert release.wait(WAIT)
        return [{"Data": "10/05/2026", "Ticker": "VALE3"}]

    monkeypatch.setattr(extrator, "processar_pdf", fake_read)
    frames = []
    reader = threading.Thread(
        target=lambda: frames.append(
            analisar_pasta_orquestrada(str(folder), workers=2, job_id=job_id, **_controls(job))
        )
    )
    reader.start()
    both_reading.wait(WAIT)
    assert manager.request_stop(job_id) is True
    release.set()
    reader.join(WAIT)

    assert not reader.is_alive()
    assert len(started) == 2
    assert frames[0].empty
    assert written == []


@pytest.mark.parametrize("parallel", [False, True])
def test_statistics_are_kept_when_nobody_stops(folder, written, job, monkeypatch, parallel):
    monkeypatch.setattr(extrator, "processar_pdf", lambda *_args, **_kwargs: [])
    read = analisar_pasta_orquestrada if parallel else extrator.analisar_pasta_ou_zip

    read(str(folder), **_controls(job))

    manager, job_id = job
    assert written == ["completed"]
    assert manager.request_stop(job_id) is False


@pytest.mark.parametrize("parallel", [False, True])
def test_failed_read_after_the_stop_writes_no_statistics(
    folder, written, job, monkeypatch, parallel
):
    manager, job_id = job

    def fail_listing(*_args, **_kwargs):
        manager.request_stop(job_id)
        raise OSError("disco indisponível")

    monkeypatch.setattr(extrator, "montar_tarefas", fail_listing)
    read = analisar_pasta_orquestrada if parallel else extrator.analisar_pasta_ou_zip

    assert read(str(folder), **_controls(job)).empty
    assert written == []


@pytest.mark.parametrize("parallel", [False, True])
def test_failed_read_without_stop_still_writes_statistics(
    folder, written, job, monkeypatch, parallel
):
    def fail_listing(*_args, **_kwargs):
        raise OSError("disco indisponível")

    monkeypatch.setattr(extrator, "montar_tarefas", fail_listing)
    read = analisar_pasta_orquestrada if parallel else extrator.analisar_pasta_ou_zip

    read(str(folder), **_controls(job))

    assert written == ["failed"]


def test_command_line_read_is_unchanged(folder, written, monkeypatch):
    read_files = []
    monkeypatch.setattr(
        extrator, "processar_pdf", lambda source, **_kwargs: read_files.append(source) or []
    )

    analisar_pasta_orquestrada(str(folder), workers=2)
    extrator.analisar_pasta_ou_zip(str(folder))

    assert len(read_files) == 12
    assert written == ["completed", "completed"]
