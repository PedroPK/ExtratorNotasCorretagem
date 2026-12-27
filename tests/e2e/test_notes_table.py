import csv
import io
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

ROOT_DIR = Path(__file__).resolve().parents[2]


def _available_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_server(url: str, timeout: float = 45.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise RuntimeError(f"Servidor não respondeu em {url} dentro do timeout.")


def _start_server(port: int, base_url: str) -> subprocess.Popen:
    env = os.environ.copy()
    env["WEBAPP_E2E_DEMO"] = "1"
    process = subprocess.Popen(
        [sys.executable, "src/webapp.py", "--port", str(port)],
        cwd=str(ROOT_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_for_server(base_url)
    except Exception:
        _stop_server(process)
        raise
    return process


def _stop_server(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


@pytest.mark.e2e
def test_notes_table_filters_pagination_and_copy_actions():
    port = _available_port()
    base_url = f"http://127.0.0.1:{port}"
    server = _start_server(port, base_url)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page_errors = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.add_init_script("""
                window.__clipboardText = '';
                window.__clipboardReject = false;
                Object.defineProperty(navigator, 'clipboard', {
                  configurable: true,
                  value: {
                    writeText: async (text) => {
                      if (window.__clipboardReject) {
                        throw new Error('clipboard recusado');
                      }
                      window.__clipboardText = text;
                    }
                  }
                });
                """)

            rows = []
            for index in range(450):
                rows.append(
                    {
                        "Data": f"{(index % 28) + 1:02d}/05/2026",
                        "Ticker": f"TICK{index:03d}",
                        "Operação": "C" if index % 2 == 0 else "V",
                        "Quantidade": index + 1,
                        "Preço": f"{index + 0.25:.2f}",
                    }
                )
            rows[-1]["Preço"] = 'valor\tcom "aspas"'

            page.route(
                "**/api/process/input",
                lambda route: route.fulfill(json={"folder": "entrada-sintetica", "total_files": 1}),
            )
            page.route(
                "**/api/process/input/start",
                lambda route: route.fulfill(json={"job_id": "notes-table-job", "total_files": 1}),
            )

            def job_status(route):
                route.fulfill(
                    json={
                        "status": "completed",
                        "message": "Concluído",
                        "processed_files": 1,
                        "total_files": 1,
                        "result": {
                            "message": "Processamento concluído",
                            "records_extracted": 450,
                            "files_received": 1,
                            "export_format": "csv",
                            "columns": ["Data", "Ticker", "Operação", "Quantidade", "Preço"],
                            "preview_rows": rows[:400],
                            "all_rows": rows,
                            "preview_truncated": True,
                            "filename": "notas.csv",
                            "download_url": "/api/download/notas.csv",
                            "sheets_text": "header",
                        },
                    }
                )

            page.route("**/api/process/status/notes-table-job", job_status)
            page.goto(base_url, timeout=15000)
            assert page.locator("#notes-result-actions").is_hidden()
            page.click("#notes-process-button")
            page.wait_for_timeout(3000)
            if not page.locator("#notes-preview-table tbody tr").count():
                raise AssertionError(
                    f"Tabela vazia após processamento; status={page.locator('#notes-status-label').inner_text()}; "
                    f"mensagem={page.locator('#notes-status-message').inner_text()}; "
                    f"page_errors={page_errors}"
                )
            page.wait_for_selector("#notes-preview-table tbody tr", timeout=15000)
            assert page.locator("#notes-sheets-block").count() == 0
            for selector in ("#notes-copy-button", "#notes-copy-all-button", "#notes-download"):
                assert page.locator(f"#notes-result-actions {selector}").is_visible()
            assert (
                page.locator("#notes-download").get_attribute("href") == "/api/download/notas.csv"
            )

            page.fill("#notes-page-size", "10")
            page.locator("#notes-page-size").press("Tab")
            assert page.locator("#notes-preview-table tbody tr").count() == 10
            assert "Página 1 de 45" in page.locator("#notes-page-info").inner_text()

            page.click("#notes-page-next")
            assert "Página 2 de 45" in page.locator("#notes-page-info").inner_text()

            page.fill('[data-testid="notes-filter-1"]', "TICK1")
            page.fill('[data-testid="notes-filter-2"]', "C")
            assert "Página 1 de" in page.locator("#notes-page-info").inner_text()
            assert page.locator("#notes-preview-table tbody tr").count() <= 10

            page.click('[data-testid="notes-copy-filtered"]')
            copied_filtered = page.evaluate("window.__clipboardText")
            filtered_lines = copied_filtered.splitlines()
            assert filtered_lines[0].split("\t") == [
                "Data",
                "Ticker",
                "Operação",
                "Quantidade",
                "Preço",
            ]
            expected_rows = [
                row for row in rows if "TICK1" in row["Ticker"] and row["Operação"] == "C"
            ]
            assert len(filtered_lines) == len(expected_rows) + 1
            assert [line.split("\t")[1] for line in filtered_lines[1:]] == [
                row["Ticker"] for row in expected_rows
            ]

            page.click('[data-testid="notes-copy-all"]')
            copied_all = page.evaluate("window.__clipboardText")
            assert len(copied_all.splitlines()) == 451
            assert copied_all.splitlines()[1].split("\t")[1] == "TICK000"
            assert (
                list(csv.reader(io.StringIO(copied_all), delimiter="\t"))[-1][-1]
                == rows[-1]["Preço"]
            )

            page.fill('[data-testid="notes-filter-1"]', "TICK9999")
            assert (
                "Nenhuma operação corresponde aos filtros."
                in page.locator("#notes-table-message").inner_text()
            )
            page.click('[data-testid="notes-copy-filtered"]')
            assert (
                "Não há operações filtradas para copiar."
                in page.locator("#notes-status-message").inner_text()
            )

            page.fill('[data-testid="notes-filter-1"]', "")
            page.fill('[data-testid="notes-filter-2"]', "")
            page.locator("#notes-page-size").evaluate(
                "(element) => { element.value = '0'; element.dispatchEvent(new Event('change', { bubbles: true })); }"
            )
            assert page.locator("#notes-page-size").input_value() == "10"
            assert "Tamanho inválido" in page.locator("#notes-status-label").inner_text()

            page.evaluate("window.__clipboardReject = true")
            page.fill('[data-testid="notes-filter-1"]', "TICK449")
            page.click('[data-testid="notes-copy-filtered"]')
            assert (
                "Não foi possível copiar automaticamente"
                in page.locator("#notes-copy-message").inner_text()
            )
            page.click('[data-testid="notes-copy-all"]')
            assert (
                "Não foi possível copiar automaticamente"
                in page.locator("#notes-copy-message").inner_text()
            )

            browser.close()
    finally:
        _stop_server(server)
