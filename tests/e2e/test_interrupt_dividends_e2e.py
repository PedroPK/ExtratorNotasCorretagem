"""Ponta a ponta: dividendos, outra aba, recarga, Encerrar e Reiniciar. Não grava screenshots.

As rotas de sistema são sempre simuladas no navegador: nada é reiniciado nem encerrado.
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT_DIR / "resouces" / "output"
E2E_PORT = 8010
BASE_URL = f"http://127.0.0.1:{E2E_PORT}"
WAIT_MS = 20000
OTHER_TAB = "Há um processamento em andamento na outra aba."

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


def _get_json(path: str, method: str = "GET") -> dict:
    request = urllib.request.Request(f"{BASE_URL}{path}", method=method)
    with urllib.request.urlopen(request, timeout=5.0) as response:
        return json.load(response)


def _exports() -> set:
    return set(OUTPUT_DIR.glob("dados_extraidos*"))


@pytest.fixture(scope="module")
def server():
    if _port_is_open():
        raise RuntimeError(f"Porta {E2E_PORT} já está em uso.")
    env = os.environ.copy()
    env["WEBAPP_E2E_DEMO"] = "1"
    before = _exports()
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
        # Apaga só as planilhas criadas durante estes testes.
        for created in _exports() - before:
            created.unlink()


@pytest.fixture
def page(server):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context()
        # Rede de segurança: sem simulação do teste, o pedido nem sai do navegador.
        context.route("**/api/system/reboot", lambda route: route.abort())
        context.route("**/api/system/shutdown", lambda route: route.abort())
        context.add_init_script("window.close = () => { window.__closeAsked = true; };")
        new_page = context.new_page()
        errors = []
        new_page.on("pageerror", lambda error: errors.append(str(error)))
        new_page.goto(server, timeout=15000)
        yield new_page
        browser.close()
        assert not errors


def _choose_image(page, tmp_path, name):
    source = tmp_path / name
    Image.new("RGB", (60, 40), "white").save(source, format="PNG")
    page.click("#tab-dividendos")
    page.set_input_files("#files", str(source))


def _start_notes(page, tmp_path, name="e2e_interrupt.pdf"):
    source = tmp_path / name
    source.write_bytes(b"%PDF-1.4\n% e2e\n")
    page.click('input[name="notes-source"][value="upload"]')
    page.set_input_files("#notes-files", str(source))
    page.click("#notes-process-button")
    expect(page.get_by_test_id("notes-stop-button")).to_be_visible()


def _confirm_stop(page, button_id):
    page.get_by_test_id(button_id).click()
    page.get_by_test_id("notes-stop-confirm").click()


def test_interrupting_dividends_brings_the_previous_table_back(page, tmp_path):
    _choose_image(page, tmp_path, "e2e_sample.png")
    page.click("#process-button")
    expect(page.locator("#status-label")).to_have_text("Concluído", timeout=WAIT_MS)
    rows = page.locator("#preview-table tbody tr").all_text_contents()
    _choose_image(page, tmp_path, "e2e_interrupt.png")
    page.click("#process-button")

    expect(page.locator("#status-message")).to_have_text("Lendo imagem...")
    page.get_by_test_id("image-stop-button").click()
    expect(page.locator("#notes-stop-description")).to_contain_text(
        "A leitura da imagem é encerrada"
    )
    page.get_by_test_id("notes-stop-confirm").click()

    expect(page.get_by_test_id("image-stop-button")).to_have_text("Interrompendo...")
    expect(page.locator("#status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    expect(page.get_by_test_id("image-previous-label")).to_have_text(
        "Resultado anterior ao processamento interrompido"
    )
    assert page.locator("#preview-table tbody tr").all_text_contents() == rows
    expect(page.locator("#file-count")).to_contain_text("e2e_interrupt.png")
    expect(page.get_by_test_id("image-stop-button")).to_be_hidden()
    expect(page.locator("#process-button")).to_be_enabled()


def test_the_other_tab_warns_and_can_interrupt(page, tmp_path):
    _start_notes(page, tmp_path)
    page.click("#tab-dividendos")

    expect(page.locator("#status-message")).to_have_text(OTHER_TAB)
    expect(page.locator("#process-button")).to_be_disabled()
    expect(page.locator("#clear-button")).to_be_disabled()
    _confirm_stop(page, "image-stop-button")

    expect(page.locator("#notes-status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    expect(page.locator("#status-message")).to_have_text(
        "Selecione ou cole uma imagem e clique em processar."
    )
    expect(page.locator("#process-button")).to_be_enabled()
    expect(page.get_by_test_id("image-stop-button")).to_be_hidden()


def test_reloading_recovers_the_running_job(page, tmp_path):
    # Segunda janela, aberta antes do processamento começar.
    other = page.context.new_page()
    other.goto(BASE_URL, timeout=15000)
    _choose_image(other, tmp_path, "e2e_sample.png")
    other.click("#process-button")
    expect(other.locator("#status-label")).to_have_text("Concluído", timeout=WAIT_MS)
    _choose_image(page, tmp_path, "e2e_interrupt.png")
    page.click("#process-button")
    expect(page.get_by_test_id("image-stop-button")).to_be_visible()

    # Processar na janela que não sabia passa a acompanhar o que já está em andamento.
    other.click("#process-button")
    expect(other.get_by_test_id("image-stop-button")).to_be_visible()
    expect(other.locator("#status-message")).to_have_text("Lendo imagem...")
    _confirm_stop(other, "image-stop-button")
    # A tabela que essa janela já mostrava volta identificada.
    expect(other.get_by_test_id("image-previous-label")).to_have_text(
        "Resultado anterior ao processamento interrompido", timeout=WAIT_MS
    )
    expect(page.locator("#status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    other.close()

    page.click("#process-button")
    expect(page.get_by_test_id("image-stop-button")).to_be_visible()
    page.reload()

    # A página abre em Notas e passa para a aba do processamento em andamento.
    expect(page.locator("#panel-dividendos")).to_be_visible()
    expect(page.locator("#status-message")).to_have_text("Lendo imagem...")
    expect(page.locator("#process-button")).to_be_disabled()
    _confirm_stop(page, "image-stop-button")
    expect(page.locator("#status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    expect(page.get_by_test_id("image-previous-label")).to_be_hidden()
    expect(page.locator("#results")).to_be_hidden()


def test_shutdown_asks_first_and_announces_only_when_the_server_is_gone(page, tmp_path):
    requests = []
    server_up = {"value": True}

    def shutdown(route):
        # Faz o que o servidor faria: pede a parada e responde na hora.
        job_id = _get_json("/api/process/current")["job"]["job_id"]
        _get_json(f"/api/process/cancel/{job_id}", method="POST")
        requests.append(job_id)
        route.fulfill(json={"status": "shutting_down", "interrupting_job": job_id})

    def current(route):
        if server_up["value"]:
            route.continue_()
        else:
            route.abort()

    page.route("**/api/system/shutdown", shutdown)
    page.route("**/api/process/current", current)
    _start_notes(page, tmp_path)
    dialog = page.get_by_test_id("system-dialog")

    page.click("#notes-shutdown-button")
    expect(page.get_by_test_id("system-dialog-continue")).to_be_focused()
    expect(page.get_by_test_id("system-dialog-confirm")).to_have_text("Interromper e encerrar")
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(page.locator("#notes-shutdown-button")).to_be_focused()
    assert requests == []
    expect(page.get_by_test_id("notes-stop-button")).to_be_enabled()

    page.click("#notes-shutdown-button")
    page.get_by_test_id("system-dialog-confirm").click()

    expect(page.locator("#notes-shutdown-button")).to_be_disabled()
    expect(page.locator("#notes-reboot-button")).to_be_disabled()
    expect(page.locator("#process-button")).to_be_disabled()
    expect(page.locator("#notes-status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    expect(page.locator("#notes-process-button")).to_be_disabled()
    expect(page.get_by_text("Servidor finalizado")).to_have_count(0)

    server_up["value"] = False

    expect(page.locator("#notes-status-message")).to_have_text(
        "Servidor finalizado. A janela será fechada.", timeout=WAIT_MS
    )
    page.wait_for_function("() => window.__closeAsked === true")
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("button", "action", "final", "warning"),
    [
        (
            "#notes-shutdown-button",
            "shutdown",
            {"status": "failed", "error": "limpeza quebrou"},
            "Não foi possível encerrar. Veja o log.",
        ),
        (
            "#notes-reboot-button",
            "reboot",
            {"status": "cancelled"},
            "Não foi possível reiniciar. Veja o log.",
        ),
    ],
)
def test_action_warning_survives_a_job_end_seen_later(
    page, tmp_path, button, action, final, warning
):
    # Tudo simulado: a falha da ação chega antes de a página ver o fim do processamento.
    job = {"job_id": "simulado", "kind": "notes", "status": "running", "total_files": 1}
    requested = []
    ended = {"value": False}
    boot_id = _get_json("/api/system/health")["boot_id"]

    def system(route):
        requested.append(action)
        route.fulfill(json={"boot_id": boot_id, "interrupting_job": "simulado"})

    def current(route):
        route.fulfill(
            json={
                "job": job if requested or started else None,
                "app_action": None,
                "app_action_error": "quebrou" if requested else None,
            }
        )

    def status(route):
        answer = final if ended["value"] else {"status": "cancelling" if requested else "running"}
        route.fulfill(json={**job, **answer})

    started = []

    def start(route):
        started.append(True)
        route.fulfill(json={"job_id": "simulado", "total_files": 1})

    page.route(f"**/api/system/{action}", system)
    page.route("**/api/process/current", current)
    page.route("**/api/process/start", start)
    page.route("**/api/process/status/simulado", status)
    _start_notes(page, tmp_path, "nota.pdf")

    page.click(button)
    page.get_by_test_id("system-dialog-confirm").click()
    expect(page.locator("#notes-status-message")).to_have_text(warning, timeout=WAIT_MS)
    expect(page.get_by_test_id("notes-stop-button")).to_be_visible()
    # As consultas seguintes, ainda "cancelling", não podem trocar o aviso.
    page.wait_for_timeout(1500)
    expect(page.locator("#notes-status-message")).to_have_text(warning, timeout=100)

    ended["value"] = True

    expect(page.get_by_test_id("notes-stop-button")).to_be_hidden(timeout=WAIT_MS)
    expect(page.locator("#notes-status-message")).to_have_text(warning)
    page.click("#tab-dividendos")
    expect(page.locator("#status-message")).to_have_text(warning)


def test_failed_reboot_is_reported_and_releases_the_page(page):
    boot_id = _get_json("/api/system/health")["boot_id"]
    page.route(
        "**/api/system/reboot",
        lambda route: route.fulfill(
            json={"status": "rebooting", "boot_id": boot_id, "interrupting_job": None}
        ),
    )
    page.route(
        "**/api/process/current",
        lambda route: route.fulfill(
            json={"job": None, "app_action": None, "app_action_error": "sem processo auxiliar"}
        ),
    )

    page.click("#notes-reboot-button")

    expect(page.get_by_test_id("system-dialog")).to_be_hidden()
    expect(page.locator("#notes-status-message")).to_have_text(
        "Não foi possível reiniciar. Veja o log.", timeout=WAIT_MS
    )
    expect(page.locator("#notes-status-label")).to_have_text(re.compile("Erro"))
    expect(page.locator("#notes-reboot-button")).to_be_enabled()
    expect(page.locator("#notes-shutdown-button")).to_be_enabled()
    expect(page.locator("#notes-process-button")).to_be_enabled()

    # Sem falha, a página só recarrega quando responde uma instância com outro boot_id.
    page.unroute("**/api/process/current")
    page.route(
        "**/api/process/current",
        lambda route: route.fulfill(
            json={"job": None, "app_action": None, "app_action_error": None}
        ),
    )
    page.evaluate("window.__beforeReboot = true")
    page.click("#notes-reboot-button")
    expect(page.locator("#notes-status-label")).to_have_text("Reiniciando")
    page.wait_for_timeout(1500)
    assert page.evaluate("window.__beforeReboot") is True

    page.route("**/api/system/health", lambda route: route.fulfill(json={"boot_id": "outro"}))
    page.wait_for_function("() => window.__beforeReboot === undefined", timeout=WAIT_MS)
    expect(page.locator("#notes-status-label")).to_have_text("Aguardando notas")
