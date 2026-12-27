"""Ponta a ponta: interromper a leitura de notas pela página. Não grava screenshots."""

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[2]
E2E_PORT = 8010
BASE_URL = f"http://127.0.0.1:{E2E_PORT}"
WAIT_MS = 20000

pytestmark = pytest.mark.e2e


def _port_is_open() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        return sock.connect_ex(("127.0.0.1", E2E_PORT)) == 0


def _wait_for_server(process: subprocess.Popen, timeout: float = 45.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("O servidor de teste encerrou antes de responder.")
        try:
            with urllib.request.urlopen(BASE_URL, timeout=1.0) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise RuntimeError(f"Servidor não respondeu em {BASE_URL} dentro do timeout.")


@pytest.fixture(scope="module")
def server():
    if _port_is_open():
        raise RuntimeError(f"Porta {E2E_PORT} já está em uso.")
    env = os.environ.copy()
    env["WEBAPP_E2E_DEMO"] = "1"
    process = subprocess.Popen(
        [sys.executable, "src/webapp.py", "--port", str(E2E_PORT), "--no-open-browser"],
        cwd=str(ROOT_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_server(process)
        yield BASE_URL
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


@pytest.fixture
def page(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        new_page = browser.new_page()
        errors = []
        new_page.on("pageerror", lambda error: errors.append(str(error)))
        new_page.goto(server, timeout=15000)
        yield new_page
        browser.close()
        assert not errors


def _upload(page, tmp_path, name):
    source = tmp_path / name
    source.write_bytes(b"%PDF-1.4\n% e2e\n")
    page.click('input[name="notes-source"][value="upload"]')
    page.set_input_files("#notes-files", str(source))


def _process(page):
    page.click("#notes-process-button")


def _wait_status(page, label):
    expect(page.locator("#notes-status-label")).to_have_text(label, timeout=WAIT_MS)


def _stop(page):
    page.get_by_test_id("notes-stop-button").click()
    page.get_by_test_id("notes-stop-confirm").click()


def test_interrupt_shows_interrupted_with_the_previous_result(page, tmp_path):
    _upload(page, tmp_path, "e2e_sample.pdf")
    _process(page)
    _wait_status(page, "Concluído")
    rows = page.locator("#notes-preview-table tbody tr").all_text_contents()
    _upload(page, tmp_path, "e2e_interrupt.pdf")
    page.fill("#notes-year", "2026")
    _process(page)

    _stop(page)

    expect(page.get_by_test_id("notes-stop-button")).to_have_text("Interrompendo...")
    expect(page.get_by_test_id("notes-stop-button")).to_be_disabled()
    _wait_status(page, "Interrompido")
    expect(page.get_by_test_id("notes-stop-announcer")).to_contain_text("Interrompido")
    expect(page.get_by_test_id("notes-previous-label")).to_have_text(
        "Resultado anterior ao processamento interrompido"
    )
    assert page.locator("#notes-preview-table tbody tr").all_text_contents() == rows
    expect(page.locator("#notes-download")).to_be_visible()
    expect(page.locator("#notes-year")).to_have_value("2026")
    expect(page.get_by_test_id("notes-stop-button")).to_be_hidden()
    expect(page.locator("#notes-process-button")).to_be_enabled()


def test_giving_up_in_the_dialog_keeps_processing(page, tmp_path):
    cancels = []
    page.on("request", lambda req: cancels.append(req.url) if "/cancel/" in req.url else None)
    _upload(page, tmp_path, "e2e_interrupt.pdf")
    _process(page)
    button = page.get_by_test_id("notes-stop-button")
    dialog = page.get_by_test_id("notes-stop-dialog")

    expect(button).to_be_visible()
    button.focus()
    page.keyboard.press("Enter")
    expect(page.get_by_test_id("notes-stop-continue")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(button).to_be_focused()
    button.click()
    page.get_by_test_id("notes-stop-continue").click()

    expect(dialog).to_be_hidden()
    expect(button).to_be_enabled()
    assert cancels == []
    # O diálogo aberto quando o processamento termina se fecha sozinho.
    button.click()
    _wait_status(page, "Concluído")
    expect(dialog).to_be_hidden()
    assert cancels == []


def test_a_new_run_completes_after_an_interrupted_one(page, tmp_path):
    _upload(page, tmp_path, "e2e_interrupt.pdf")
    _process(page)
    _stop(page)
    _wait_status(page, "Interrompido")
    expect(page.get_by_test_id("notes-previous-label")).to_have_text("Não há resultado anterior.")
    expect(page.locator("#notes-results")).to_be_hidden()

    _upload(page, tmp_path, "e2e_sample.pdf")
    _process(page)

    _wait_status(page, "Concluído")
    expect(page.get_by_test_id("notes-previous-label")).to_be_hidden()
    assert page.locator("#notes-preview-table tbody tr").count() == 4


def test_failed_stop_request_says_so_and_can_be_retried(page, tmp_path):
    _upload(page, tmp_path, "e2e_interrupt.pdf")
    page.route("**/api/process/cancel/*", lambda route: route.abort())
    _process(page)
    _stop(page)

    expect(page.locator("#notes-status-message")).to_have_text(
        "Não foi possível interromper. O processamento continua."
    )
    expect(page.get_by_test_id("notes-stop-button")).to_be_enabled()

    page.unroute("**/api/process/cancel/*")
    _stop(page)
    _wait_status(page, "Interrompido")


def test_late_stop_shows_the_result_with_a_notice(page, tmp_path):
    _upload(page, tmp_path, "e2e_interrupt.pdf")
    page.route(
        "**/api/process/cancel/*",
        lambda route: route.fulfill(json={"accepted": False, "status": "running"}),
    )
    _process(page)
    _stop(page)

    _wait_status(page, "Concluído")
    expect(page.locator("#notes-status-message")).to_have_text(
        "O processamento terminou antes de ser interrompido."
    )
    assert page.locator("#notes-preview-table tbody tr").count() == 4


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (
            {"status": 404, "json": {"detail": "Job não encontrado."}},
            "A aplicação foi reiniciada e este processamento não existe mais",
        ),
        ({"json": {"status": "failed", "error": "disco cheio"}}, "disco cheio"),
    ],
)
def test_lost_contact_and_failure_leave_the_page_usable(page, tmp_path, answer, message):
    # Respostas simuladas: nenhum processamento é criado no servidor.
    calls = []

    def status(route):
        calls.append(route.request.url)
        if len(calls) < 3:
            route.abort()
        else:
            route.fulfill(**answer)

    page.route(
        "**/api/process/start",
        lambda route: route.fulfill(json={"job_id": "simulado", "total_files": 1}),
    )
    page.route("**/api/process/status/simulado", status)
    _upload(page, tmp_path, "nota.pdf")
    _process(page)

    expect(page.locator("#notes-status-message")).to_have_text(
        "Sem contato com a aplicação. Tentando de novo..."
    )
    expect(page.locator("#notes-status-message")).to_have_text(message, timeout=WAIT_MS)
    expect(page.get_by_test_id("notes-stop-button")).to_be_hidden()
    expect(page.locator("#notes-process-button")).to_be_enabled()
