"""Gerenciador: ação do sistema, espera e falha da parada (BR2.1, BR3.2, BR3.5, BR3.6)."""

import threading

import pytest

from processing_jobs import (
    ActionPendingError,
    AppStoppingError,
    JobBusyError,
    ProcessingJobManager,
)

WAIT = 10


@pytest.fixture
def manager():
    return ProcessingJobManager()


def _running(manager):
    job_id = manager.start("notes", 1)
    assert manager.mark_running(job_id)
    return job_id


@pytest.mark.parametrize("action", ["reboot", "shutdown"])
def test_pending_action_refuses_new_starts(manager, action):
    assert manager.block_starts(action) == (True, None)

    with pytest.raises(AppStoppingError) as refused:
        manager.start("image", 1)

    assert isinstance(refused.value, JobBusyError)
    assert refused.value.job_id is None
    assert manager.app_action == action
    assert manager.current() is None


def test_same_action_again_answers_like_the_first(manager):
    job_id = _running(manager)
    assert manager.block_starts("reboot") == (True, job_id)
    manager.finish(job_id, "completed", result={})

    assert manager.block_starts("reboot") == (False, job_id)


def test_the_other_action_is_refused(manager):
    manager.block_starts("shutdown")

    with pytest.raises(ActionPendingError) as refused:
        manager.block_starts("reboot")

    assert refused.value.pending == "shutdown"
    assert manager.app_action == "shutdown"


def test_wait_idle_returns_only_after_the_active_job_ends(manager):
    job_id = _running(manager)
    returned = threading.Event()
    waiter = threading.Thread(target=lambda: (manager.wait_idle(), returned.set()), daemon=True)
    waiter.start()

    assert not returned.wait(0.2)
    manager.request_stop(job_id)
    assert not returned.wait(0.2)
    manager.finish(job_id, "cancelled")

    assert returned.wait(WAIT)


@pytest.mark.parametrize("state", ["queued", "running", "completed", "cancelled"])
def test_fail_stop_only_applies_to_a_cancelling_job(manager, state):
    job_id = manager.start("notes", 1)
    if state != "queued":
        manager.mark_running(job_id)
    if state in ("completed", "cancelled"):
        manager.finish(job_id, state)

    assert manager.fail_stop(job_id, "disco cheio") is False
    assert manager.get(job_id)["status"] == state


def test_fail_stop_ends_a_cancelling_job_as_failed(manager):
    job_id = _running(manager)
    manager.request_stop(job_id)

    assert manager.fail_stop(job_id, "disco cheio") is True

    job = manager.current()
    assert (job["job_id"], job["status"], job["error"]) == (job_id, "failed", "disco cheio")
    assert manager.start("notes", 1) != job_id


def test_failure_reason_stays_until_the_next_action(manager):
    manager.block_starts("reboot")
    manager.unblock_starts("sem processo auxiliar")

    assert manager.app_action is None
    assert manager.app_action_error == "sem processo auxiliar"
    assert manager.start("notes", 1)
    manager.block_starts("shutdown")
    assert manager.app_action_error is None
    with pytest.raises(ValueError):
        manager.block_starts("desligar")
