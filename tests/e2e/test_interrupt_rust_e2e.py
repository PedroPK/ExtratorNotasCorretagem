"""Ponta a ponta contra o servidor Rust em modo demonstração. Não grava screenshots.

O servidor é criado por este teste, numa porta livre e numa raiz temporária: nenhuma
planilha vai para ``resouces/output``. O Reiniciar é de verdade, só sobre ele.
"""

import json
import os
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT_DIR = Path(__file__).resolve().parents[2]
BINARY = ROOT_DIR / "rust" / "target" / "debug" / ("webapp.exe" if os.name == "nt" else "webapp")
WAIT_MS = 30000

pytestmark = pytest.mark.e2e

PROPERTIES = """\
input.folder=resouces/input
output.folder=resouces/output
logs.folder=resouces/output/logs
stats.folder=resouces/output/stats
orchestration.jobs.folder=resouces/output/jobs
orchestration.enabled=false
"""


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _get_json(url: str, method: str = "GET") -> dict:
    request = urllib.request.Request(url, method=method)
    with urllib.request.urlopen(request, timeout=5.0) as response:
        return json.load(response)


def _wait_for_server(process: subprocess.Popen, url: str, timeout: float = 45.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("O servidor de teste encerrou antes de responder.")
        try:
            _get_json(f"{url}/api/system/health")
            return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise RuntimeError(f"Servidor não respondeu em {url} dentro do timeout.")


@pytest.fixture(scope="module")
def binary():
    if shutil.which("cargo") is None:
        pytest.skip("cargo não encontrado no PATH: o servidor Rust não pode ser compilado.")
    subprocess.run(
        ["cargo", "build", "--manifest-path", "rust/Cargo.toml", "--bin", "webapp"],
        cwd=str(ROOT_DIR),
        check=True,
    )
    return BINARY


@pytest.fixture
def server(binary, tmp_path):
    root = tmp_path / "raiz"
    (root / "resouces").mkdir(parents=True)
    (root / "resouces" / "application.properties").write_text(PROPERTIES, encoding="utf-8")
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["WEBAPP_E2E_DEMO"] = "1"
    env.pop("EXTRATOR_ORQUESTRATION", None)
    process = subprocess.Popen(
        [str(binary), "--host", "127.0.0.1", "--port", str(port), "--no-open-browser"],
        cwd=str(root),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_server(process, url)
        yield {"url": url, "process": process, "output": root / "resouces" / "output"}
    finally:
        # No Windows o reinício cria outro processo: ele é encerrado pela própria porta.
        try:
            _get_json(f"{url}/api/system/shutdown", method="POST")
            process.wait(timeout=5)
        except (urllib.error.URLError, OSError, subprocess.TimeoutExpired):
            pass
        if process.poll() is None:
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
        new_page.goto(server["url"], timeout=15000)
        yield new_page
        browser.close()
        assert not errors


def _exports(server) -> list:
    return sorted(server["output"].glob("dados_extraidos*"))


def _start_notes(page, tmp_path, name):
    source = tmp_path / name
    source.write_bytes(b"%PDF-1.4\n% e2e\n")
    page.click('input[name="notes-source"][value="upload"]')
    page.set_input_files("#notes-files", str(source))
    page.get_by_test_id("notes-process-button").click()


def _process_image(page, tmp_path, name):
    source = tmp_path / name
    Image.new("RGB", (60, 40), "white").save(source, format="PNG")
    page.get_by_test_id("tab-dividendos").click()
    page.set_input_files("#files", str(source))
    page.get_by_test_id("dividend-process-button").click()


def test_interrupting_notes(server, page, tmp_path):
    _start_notes(page, tmp_path, "e2e_interrupt.pdf")
    page.get_by_test_id("notes-stop-button").click()
    page.get_by_test_id("notes-stop-confirm").click()

    expect(page.locator("#notes-status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    expect(page.get_by_test_id("notes-stop-button")).to_be_hidden()
    expect(page.get_by_test_id("notes-process-button")).to_be_enabled()
    assert _exports(server) == []


def test_interrupting_dividends_brings_the_previous_table_back(page, tmp_path):
    _process_image(page, tmp_path, "e2e_sample.png")
    expect(page.locator("#status-label")).to_have_text("Concluído", timeout=WAIT_MS)
    rows = page.locator("#preview-table tbody tr").all_text_contents()
    assert len(rows) == 3

    _process_image(page, tmp_path, "e2e_interrupt.png")
    page.get_by_test_id("image-stop-button").click()
    page.get_by_test_id("notes-stop-confirm").click()

    expect(page.locator("#status-label")).to_have_text("Interrompido", timeout=WAIT_MS)
    expect(page.get_by_test_id("image-previous-label")).to_be_visible()
    assert page.locator("#preview-table tbody tr").all_text_contents() == rows


def test_reloading_recovers_the_running_job(page, tmp_path):
    _start_notes(page, tmp_path, "e2e_interrupt.pdf")
    expect(page.get_by_test_id("notes-stop-button")).to_be_visible()

    page.reload()

    expect(page.get_by_test_id("notes-stop-button")).to_be_visible()
    expect(page.get_by_test_id("notes-process-button")).to_be_disabled()
    page.get_by_test_id("notes-stop-button").click()
    page.get_by_test_id("notes-stop-confirm").click()
    expect(page.locator("#notes-status-label")).to_have_text("Interrompido", timeout=WAIT_MS)


def test_reboot_stops_the_job_and_comes_back_with_an_empty_screen(server, page, tmp_path):
    _start_notes(page, tmp_path, "e2e_sample.pdf")
    expect(page.locator("#notes-status-label")).to_have_text("Concluído", timeout=WAIT_MS)
    exports = _exports(server)
    assert len(exports) == 1
    boot_id = _get_json(f"{server['url']}/api/system/health")["boot_id"]

    _start_notes(page, tmp_path, "e2e_interrupt.pdf")
    expect(page.get_by_test_id("notes-stop-button")).to_be_visible()
    page.evaluate("window.__beforeReboot = true")
    page.get_by_test_id("notes-reboot-button").click()
    page.get_by_test_id("system-dialog-confirm").click()

    # A marca some quando a página recarrega, já servida pela nova instância.
    page.wait_for_function("() => window.__beforeReboot === undefined", timeout=WAIT_MS)
    assert _get_json(f"{server['url']}/api/system/health")["boot_id"] != boot_id
    assert _get_json(f"{server['url']}/api/process/current")["job"] is None
    expect(page.locator("#notes-status-label")).to_have_text("Aguardando notas")
    expect(page.get_by_test_id("notes-download")).to_be_hidden()
    expect(page.get_by_test_id("notes-stop-button")).to_be_hidden()
    assert _exports(server) == exports
    if os.name != "nt":
        # `exec` mantém o mesmo processo.
        assert server["process"].poll() is None
