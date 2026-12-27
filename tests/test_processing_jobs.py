"""Testes do gerenciador de processamentos (BR3.1 a BR3.5)."""

import pytest

from processing_jobs import JobBusyError, JobNotFoundError, ProcessingJobManager


@pytest.fixture
def manager():
    return ProcessingJobManager()


def _running(manager):
    job_id = manager.start("notes", 3)
    assert manager.mark_running(job_id)
    return job_id


def test_only_one_active_job_at_a_time(manager):
    job_id = _running(manager)

    with pytest.raises(JobBusyError) as refused:
        manager.start("notes", 1)

    assert refused.value.job_id == job_id
    manager.finish(job_id, "completed", result={})
    assert manager.start("notes", 1) != job_id


@pytest.mark.parametrize("started", [False, True])
def test_stop_is_accepted_while_queued_or_processing(manager, started):
    job_id = manager.start("notes", 1)
    if started:
        manager.mark_running(job_id)

    assert manager.request_stop(job_id) is True
    assert manager.request_stop(job_id) is True
    assert manager.get(job_id)["status"] == "cancelling"
    assert manager.stop_requested(job_id) is True


@pytest.mark.parametrize("final", ["completed", "failed"])
def test_stop_is_refused_after_the_job_ended(manager, final):
    job_id = _running(manager)
    manager.finish(job_id, final)

    assert manager.request_stop(job_id) is False
    assert manager.get(job_id)["status"] == final


def test_stop_of_unknown_job_is_an_error(manager):
    with pytest.raises(JobNotFoundError):
        manager.request_stop("desconhecido")


def test_point_of_no_return_is_idempotent_and_closes_the_door(manager):
    job_id = _running(manager)

    assert manager.begin_commit(job_id) is True
    assert manager.begin_commit(job_id) is True
    assert manager.request_stop(job_id) is False
    assert manager.get(job_id)["phase"] == "writing"


def test_accepted_stop_blocks_the_point_of_no_return(manager):
    job_id = _running(manager)
    manager.request_stop(job_id)

    assert manager.begin_commit(job_id) is False
    assert manager.get(job_id)["phase"] == "processing"


@pytest.mark.parametrize("reported", ["failed", "completed"])
def test_outcome_after_accepted_stop_is_cancelled(manager, reported):
    job_id = _running(manager)
    manager.request_stop(job_id)

    manager.finish(job_id, reported, result={"rows": 1}, error="falha na leitura")

    job = manager.get(job_id)
    assert job["status"] == "cancelled"
    assert job["result"] is None and job["error"] is None


def test_cancelling_never_goes_back(manager):
    job_id = manager.start("notes", 2)
    manager.request_stop(job_id)
    message = manager.get(job_id)["message"]

    assert manager.mark_running(job_id) is False
    manager.update_progress(job_id, processed_files=1, message="Processando arquivo: x.pdf")

    job = manager.get(job_id)
    assert job["status"] == "cancelling"
    assert job["processed_files"] == 1
    assert job["message"] == message
    with pytest.raises(ValueError):
        manager.update_progress(job_id, status="running")
