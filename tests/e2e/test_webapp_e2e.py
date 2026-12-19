import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

# Caminhos para salvar os prints
ROOT_DIR = Path(__file__).resolve().parents[2]
IMG_DIR = ROOT_DIR / "docs" / "img"
IMG_DIR.mkdir(parents=True, exist_ok=True)
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

E2E_PORT = 8010
BASE_URL = f"http://127.0.0.1:{E2E_PORT}"


def _port_is_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        return sock.connect_ex((host, port)) == 0


def _wait_for_server(url: str, timeout: float = 45.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise RuntimeError(f"Servidor não respondeu em {url} dentro do timeout.")


def _create_sample_pdf() -> str:
    pdf_path = FIXTURES_DIR / "e2e_sample.pdf"
    if not pdf_path.exists():
        pdf_path.write_bytes(b"%PDF-1.4\n% e2e sample\n")
    return str(pdf_path)


def _create_sample_image() -> str:
    image_path = FIXTURES_DIR / "e2e_sample.png"
    if image_path.exists():
        return str(image_path)

    try:
        from PIL import Image
    except ImportError:
        image_path.write_bytes(
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0bIDATx\x9cc``\x00\x00\x00\x03\x00\x01h&Y\r\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        return str(image_path)

    image = Image.new("RGB", (1200, 700), "white")
    image.save(image_path, format="PNG")
    return str(image_path)



def _start_server() -> subprocess.Popen:
    env = os.environ.copy()
    env["WEBAPP_E2E_DEMO"] = "1"
    process = subprocess.Popen(
        [sys.executable, "src/webapp.py", "--port", str(E2E_PORT)],
        cwd=str(ROOT_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    _wait_for_server(BASE_URL)
    return process


def _stop_server(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


@pytest.mark.e2e
@pytest.mark.skipif(os.getenv("CI"), reason="Evita rodar em CI sem servidor web")
def test_process_notes_from_configured_input_folder():
    if _port_is_open("127.0.0.1", E2E_PORT):
        raise RuntimeError(f"Porta {E2E_PORT} já está em uso.")

    server = _start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page_errors = []
            requests = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))

            def input_status(route):
                route.fulfill(json={"folder": "pasta-configurada", "total_files": 1})

            def start_job(route):
                requests.append(route.request.url)
                route.fulfill(json={"job_id": "test-job", "total_files": 1})

            def job_status(route):
                route.fulfill(json={
                    "status": "completed",
                    "message": "Concluído",
                    "processed_files": 1,
                    "total_files": 1,
                    "result": {"message": "Concluído", "preview_rows": [], "columns": []},
                })

            page.route("**/api/process/input", input_status)
            page.route("**/api/process/input/start", start_job)
            page.route("**/api/process/status/test-job", job_status)
            page.goto(BASE_URL, timeout=15000)
            page.wait_for_function(
                "() => document.querySelector('#notes-input-summary').textContent.includes('pasta-configurada')"
            )
            page.click("#notes-process-button")
            page.wait_for_function(
                "() => document.querySelector('#notes-status-label').textContent === 'Concluído'"
            )

            assert len(requests) == 1
            assert not page_errors
            browser.close()
    finally:
        _stop_server(server)


@pytest.mark.e2e
@pytest.mark.skipif(os.getenv("CI"), reason="Evita rodar em CI sem servidor web")
def test_worker_cards_keep_position_when_files_change():
    if _port_is_open("127.0.0.1", E2E_PORT):
        raise RuntimeError(f"Porta {E2E_PORT} já está em uso.")

    server = _start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            state = {"files": ["Marco.pdf", "Abril.pdf"]}
            page.route("**/api/process/input", lambda route: route.fulfill(
                json={"folder": "entrada", "total_files": 3}
            ))
            page.route("**/api/process/input/start", lambda route: route.fulfill(
                json={"job_id": "workers-test", "total_files": 3}
            ))

            def job_status(route):
                route.fulfill(json={
                    "status": "running", "message": "Processando",
                    "processed_files": 0, "total_files": 3, "workers": 2,
                    "worker_states": [
                        {"id": 1, "file": state["files"][0], "origin": None},
                        {"id": 2, "file": state["files"][1], "origin": None},
                    ],
                })

            page.route("**/api/process/status/workers-test", job_status)
            page.goto(BASE_URL, timeout=15000)
            page.click("#notes-process-button")
            cards = page.locator("#notes-workers-list li")
            page.wait_for_function(
                "() => document.querySelectorAll('#notes-workers-list li').length === 2"
            )
            assert cards.all_text_contents() == [
                "Worker 01: Marco.pdf", "Worker 02: Abril.pdf"
            ]
            cards.nth(1).evaluate("(element) => { element.dataset.testIdentity = 'fixed'; }")
            state["files"] = ["Maio.pdf", "Abril.pdf"]
            page.wait_for_function(
                "() => document.querySelector('#notes-workers-list li').textContent.includes('Maio.pdf')"
            )
            assert cards.all_text_contents() == [
                "Worker 01: Maio.pdf", "Worker 02: Abril.pdf"
            ]
            assert cards.nth(1).get_attribute("data-test-identity") == "fixed"
            state["files"] = [None, "Abril.pdf"]
            page.wait_for_function(
                "() => document.querySelector('#notes-workers-list li').textContent.includes('Aguardando arquivo')"
            )
            assert cards.all_text_contents() == [
                "Worker 01: Aguardando arquivo", "Worker 02: Abril.pdf"
            ]
            browser.close()
    finally:
        _stop_server(server)


@pytest.mark.e2e
@pytest.mark.skipif(os.getenv("CI"), reason="Evita rodar em CI sem servidor web")
def test_webapp_e2e():
    """
    Teste E2E: sobe servidor local, faz upload e captura prints com preview e download visíveis.
    """
    if _port_is_open("127.0.0.1", E2E_PORT):
        raise RuntimeError(
            f"Porta {E2E_PORT} já está em uso. Feche o processo da porta antes de rodar o E2E."
        )

    server = _start_server()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1600, "height": 1300})
            page.goto(BASE_URL, timeout=15000)
            page.click("#tab-dividendos")
            page.wait_for_selector("#panel-dividendos:not(.hidden)")
            page.wait_for_selector("#upload-form")
            page.screenshot(path=str(IMG_DIR / "webapp_upload.png"), full_page=True)

            # Faz upload da imagem de exemplo
            page.set_input_files("#files", _create_sample_image())
            page.screenshot(path=str(IMG_DIR / "webapp_upload_selected.png"), full_page=True)

            # Processa e aguarda o preview
            page.click("#process-button")
            page.wait_for_selector("#results:not(.hidden)", timeout=15000)
            page.wait_for_selector("#preview-table tbody tr", timeout=15000)
            page.locator("#progress-wrap").scroll_into_view_if_needed()
            page.screenshot(path=str(IMG_DIR / "webapp_progress.png"), full_page=True)
            page.locator("#results").scroll_into_view_if_needed()
            page.screenshot(path=str(IMG_DIR / "webapp_preview.png"), full_page=True)

            # Captura estado com texto pronto para copiar no Sheets
            page.wait_for_selector("#sheets-block:not(.hidden)", timeout=15000)
            page.locator("#sheets-block").scroll_into_view_if_needed()
            page.screenshot(path=str(IMG_DIR / "webapp_sheets.png"), full_page=True)

            page.click("#tab-notas")
            page.wait_for_selector("#panel-notas:not(.hidden)")
            page.screenshot(path=str(IMG_DIR / "webapp_notes.png"), full_page=True)

            page.click('input[name="notes-source"][value="upload"]')
            page.set_input_files("#notes-files", _create_sample_pdf())
            page.screenshot(path=str(IMG_DIR / "webapp_notes_upload.png"), full_page=True)

            page.click("#notes-process-button")
            page.wait_for_selector("#notes-progress-wrap:not(.hidden)", timeout=15000)
            page.wait_for_function(
                "() => (document.getElementById('notes-status-message').textContent || '').includes('Processando arquivo:')",
                timeout=15000,
            )
            page.locator("#notes-progress-wrap").scroll_into_view_if_needed()
            page.screenshot(path=str(IMG_DIR / "webapp_notes_progress.png"), full_page=True)
            page.wait_for_selector("#notes-results:not(.hidden)", timeout=20000)
            page.wait_for_selector("#notes-preview-table tbody tr", timeout=15000)
            page.locator("#notes-results").scroll_into_view_if_needed()
            page.screenshot(path=str(IMG_DIR / "webapp_notes_preview.png"), full_page=True)
            page.wait_for_selector("#notes-sheets-block:not(.hidden)", timeout=15000)
            page.locator("#notes-download").scroll_into_view_if_needed()
            page.screenshot(path=str(IMG_DIR / "webapp_notes_sheets.png"), full_page=True)

            browser.close()
    finally:
        _stop_server(server)

if __name__ == "__main__":
    test_webapp_e2e()
