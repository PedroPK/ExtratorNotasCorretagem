#!/usr/bin/env python3
"""Aplicação web para upload, processamento e visualização dos resultados."""

from __future__ import annotations

import logging
import mimetypes
import os
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from PIL import Image

from config import get_config
from feature_flags import orchestration_enabled
from extratorNotasCorretagem import (
    _count_total_pdfs,
    _filter_dataframe_by_ticker,
    analisar_pasta_ou_zip,
    exportar_dados,
    ordenar_dados_por_data,
)
from processing_jobs import (
    ActionPendingError,
    JobBusyError,
    JobNotFoundError,
    ProcessingJobManager,
    discard_folders,
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Extrator Notas Corretagem",
    description="Frontend web para upload de PDFs/ZIPs, processamento e download dos resultados.",
)

config = get_config()
OUTPUT_DIR = Path(config.resolve_path(config.get_output_folder()))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

_JOBS_LOCK = threading.Lock()
_PROCESS_JOBS: Dict[str, Dict[str, Any]] = {}
_JOB_MANAGER = ProcessingJobManager(_PROCESS_JOBS, _JOBS_LOCK)
_OCR_ENGINE: Any = None

# Modo demonstração: este nome de arquivo fica em andamento até ser interrompido
# (ou até o prazo), para os testes de ponta a ponta e as capturas de tela.
_DEMO_HOLD_FILE = "e2e_interrupt.pdf"
_DEMO_HOLD_SECONDS = 10.0
_DEMO_HOLD_IMAGE_STEM = "e2e_interrupt"

# Porta do servidor e do processo auxiliar do reinício (BR3.8).
_DEFAULT_PORT = 8010

# Segurança: encerrar e reiniciar só ficam disponíveis quando o app é iniciado via CLI.
app.state.allow_shutdown = False

# Identifica esta instância do processo. Muda depois de um reboot, para a página
# saber que o código novo já está no ar.
BOOT_ID = uuid.uuid4().hex
SERVER_STARTED_AT = datetime.now()

# Espera a porta liberar e substitui este processo auxiliar pela nova instância.
_RESTART_HELPER = """
import os
import socket
import sys
import time

time.sleep(float(sys.argv[1]))
port = int(sys.argv[2])
command = sys.argv[3:]

def port_is_free(listen_port):
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind(("0.0.0.0", listen_port))
        return True
    except OSError:
        return False
    finally:
        probe.close()

for _ in range(40):
    if port_is_free(port):
        os.execv(command[0], command)
    time.sleep(0.25)

raise SystemExit("A porta %s continuou ocupada; a nova instância não foi iniciada." % port)
"""


def _schedule_browser_open(url: str, delay_seconds: float = 1.0) -> None:
    """Agenda abertura do navegador sem bloquear a subida do servidor."""

    def _open() -> None:
        try:
            webbrowser.open(url, new=2, autoraise=True)
        except Exception as exc:  # pragma: no cover - comportamento depende do SO/ambiente.
            print(f"Aviso: não foi possível abrir o navegador automaticamente ({exc}).")

    timer = threading.Timer(max(delay_seconds, 0.0), _open)
    timer.daemon = True
    timer.start()


def _schedule_server_shutdown(delay_seconds: float = 0.8) -> None:
    """Agenda o desligamento do processo atual para permitir resposta HTTP antes do encerramento."""

    def _shutdown() -> None:
        os.kill(os.getpid(), signal.SIGTERM)

    timer = threading.Timer(max(delay_seconds, 0.0), _shutdown)
    timer.daemon = True
    timer.start()


def _configured_port() -> int:
    """Porta desta instância, lida dos argumentos usados para subir o servidor."""
    args = sys.argv[1:]
    if "--port" in args:
        index = args.index("--port")
        if index + 1 < len(args):
            return int(args[index + 1])
    for arg in args:
        if arg.startswith("--port="):
            return int(arg.split("=", 1)[1])
    return _DEFAULT_PORT


def _restart_command() -> List[str]:
    """Mesmo interpretador e argumentos, sem abrir outra aba do navegador."""
    command = [
        arg
        for arg in [sys.executable, *sys.argv]
        if arg not in {"--open-browser", "--no-open-browser"}
    ]
    command.append("--no-open-browser")
    return command


def _spawn_restart_helper(delay_seconds: float, command: List[str], port: int) -> None:
    """Sobe um processo separado que espera a porta e inicia a nova instância."""
    launcher = [sys.executable, "-c", _RESTART_HELPER, str(delay_seconds), str(port), *command]
    kwargs: Dict[str, Any] = {"close_fds": True}
    if os.name == "nt":
        # Nova janela de console: a instância reiniciada continua visível depois que este processo morre.
        kwargs["creationflags"] = (
            subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(launcher, **kwargs)


def _schedule_server_reboot(delay_seconds: float = 0.4) -> None:
    """Encerra este processo e sobe outro, para carregar código novo do disco."""
    _spawn_restart_helper(delay_seconds, _restart_command(), _configured_port())
    print("Reiniciando a aplicação para carregar o código atual...")
    _schedule_server_shutdown(delay_seconds=0.6)


def _run_system_action(action: str, job_id: str | None) -> None:
    """Espera o processamento parar (ou gravar) e só então reinicia ou encerra."""
    try:
        _JOB_MANAGER.wait_idle()
        job = _JOB_MANAGER.get(job_id) if job_id else None
        if job and job.get("status") == "failed":
            reason = job.get("error") or job.get("message") or "Falha no processamento."
            logger.error(
                "Ação %s cancelada: o processamento %s falhou (%s).", action, job_id, reason
            )
            _JOB_MANAGER.unblock_starts(reason)
            return
        if job:
            # Sobra de arquivo não impede a ação; o caminho fica no log (BR3.4).
            logger.info("Processamento %s encerrado antes da ação: %s", job_id, job.get("message"))
        if action == "reboot":
            _schedule_server_reboot()
        else:
            _schedule_server_shutdown()
    except Exception as exc:
        logger.exception("Falha ao executar a ação %s.", action)
        _JOB_MANAGER.unblock_starts(str(exc))


def _request_system_action(action: str) -> str | None:
    """Bloqueia inícios, pede a parada e devolve o job que será interrompido."""
    try:
        created, job_id = _JOB_MANAGER.block_starts(action)
    except ActionPendingError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not created:
        return job_id

    try:
        if job_id:
            # Recusado quando a planilha já está sendo gravada: a espera cobre esse caso.
            _JOB_MANAGER.request_stop(job_id)
        threading.Thread(
            target=_run_system_action, args=(action, job_id), name="system-action", daemon=True
        ).start()
    except Exception as exc:
        logger.exception("Falha ao registrar a ação %s.", action)
        _JOB_MANAGER.unblock_starts(str(exc))
        raise HTTPException(
            status_code=500, detail=f"Não foi possível registrar o pedido: {exc}"
        ) from exc
    return job_id


def _normalize_date(date_text: str) -> str:
    raw = (date_text or "").strip()
    if not raw:
        return ""

    for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(raw, date_format).strftime("%d/%m/%Y")
        except ValueError:
            continue

    matches = re.search(r"(\d{2})[\/-](\d{2})[\/-](\d{2,4})", raw)
    if not matches:
        return raw

    day, month, year = matches.groups()
    if len(year) == 2:
        year = f"20{year}"
    return f"{day}/{month}/{year}"


def _normalize_qty(qty_text: str) -> str:
    digits_only = re.sub(r"[^0-9]", "", (qty_text or "").strip())
    if not digits_only:
        return ""
    return str(int(digits_only))


def _normalize_number(value_text: str, decimal_places: int) -> str:
    cleaned = re.sub(r"[^0-9,.-]", "", (value_text or "").strip())
    if not cleaned:
        return ""

    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    else:
        cleaned = cleaned.replace(",", ".")

    try:
        numeric = float(cleaned)
    except ValueError:
        return ""
    return f"{numeric:.{decimal_places}f}"


def _extract_dividend_rows_from_ocr_text(ocr_text: str, fallback_date: str) -> pd.DataFrame:
    lines = [line.strip() for line in (ocr_text or "").splitlines() if line.strip()]
    records: List[Dict[str, Any]] = []

    ticker_pattern = re.compile(r"\b([A-Z]{4}\d{1,2})\b")
    date_pattern = re.compile(r"(\d{2}[\/-]\d{2}[\/-]\d{2,4})")
    value_pattern = re.compile(r"R\$\s*([\d.,]+)", re.IGNORECASE)
    s_qty_pattern = re.compile(r"S/\s*(\d[\d.,]*)", re.IGNORECASE)
    before_r_pattern = re.compile(r"([\d.,]+)\s+R\$", re.IGNORECASE)

    today_pattern = re.compile(r"^hoje$", re.IGNORECASE)

    active_date = _normalize_date(fallback_date)
    if not active_date:
        for line in lines:
            if today_pattern.match(line):
                active_date = datetime.now().strftime("%d/%m/%Y")
                break
            date_match = date_pattern.search(line)
            if date_match:
                active_date = _normalize_date(date_match.group(1))
                break

    i = 0
    while i < len(lines):
        line = lines[i]

        if today_pattern.match(line):
            active_date = datetime.now().strftime("%d/%m/%Y")
        else:
            date_match = date_pattern.search(line)
            if date_match:
                active_date = _normalize_date(date_match.group(1))

        if any(word in line.upper() for word in ("DIVID", "REND", "JCP")):
            window = [line]
            j = i + 1
            while j < len(lines) and len(window) < 6:
                next_line = lines[j]
                if date_pattern.search(next_line) or today_pattern.match(next_line):
                    break
                if any(word in next_line.upper() for word in ("DIVID", "REND", "JCP")):
                    break
                window.append(next_line)
                j += 1

            window_text = " ".join(window)

            ticker_match = ticker_pattern.search(window_text)
            value_match = value_pattern.search(window_text)

            if ticker_match and value_match:
                ticker = ticker_match.group(1).upper()
                value_text = _normalize_number(value_match.group(1), 2).replace(".", ",")

                qty_text = ""

                s_qty_match = s_qty_pattern.search(window_text)
                if s_qty_match:
                    qty_text = _normalize_qty(s_qty_match.group(1))

                if not qty_text:
                    before_r_match = before_r_pattern.search(window_text)
                    if before_r_match:
                        qty_text = _normalize_qty(before_r_match.group(1))

                if not qty_text:
                    for wline in window:
                        if re.match(r"^[\d.,]+$", wline) and "R$" not in wline.upper():
                            qty_text = _normalize_qty(wline)
                            break

                if qty_text and value_text:
                    records.append(
                        {
                            "Data": active_date or "",
                            "Ticker": ticker,
                            "Tipo": "D",
                            "Quantidade": qty_text,
                            "Valor Recebido": value_text,
                        }
                    )

        i += 1

    if not records:
        return pd.DataFrame(columns=["Data", "Ticker", "Tipo", "Quantidade", "Valor Recebido"])

    df = pd.DataFrame(records)
    return df[["Data", "Ticker", "Tipo", "Quantidade", "Valor Recebido"]]


def _build_sheets_payload(df: pd.DataFrame) -> Dict[str, Any]:
    sheets_columns = ["Data", "Ticker", "Tipo", "Quantidade", "Valor Recebido"]
    safe_df = df.copy() if not df.empty else pd.DataFrame(columns=sheets_columns)
    for column in sheets_columns:
        if column not in safe_df.columns:
            safe_df[column] = ""
    safe_df = safe_df[sheets_columns]

    if not safe_df.empty and "Data" in safe_df.columns:
        try:
            safe_df = safe_df.copy()
            safe_df["_data_dt"] = pd.to_datetime(
                safe_df["Data"], format="%d/%m/%Y", errors="coerce"
            )
            safe_df = safe_df.sort_values("_data_dt", ascending=True).drop(columns=["_data_dt"])
            safe_df = safe_df.reset_index(drop=True)
        except Exception:
            pass

    preview_rows = safe_df.to_dict(orient="records")
    sheets_lines = ["\t".join(sheets_columns)]
    for row in preview_rows:
        sheets_lines.append("\t".join(str(row.get(column, "")) for column in sheets_columns))

    return {
        "message": f"Processamento concluído com {len(preview_rows)} registro(s).",
        "records_extracted": len(preview_rows),
        "files_received": 1,
        "export_format": "sheets",
        "columns": sheets_columns,
        "preview_rows": preview_rows,
        "filename": None,
        "download_url": None,
        "sheets_text": "\n".join(sheets_lines),
    }


def _build_e2e_demo_image_payload() -> Dict[str, Any]:
    df = pd.DataFrame(
        {
            "Data": ["10/05/2026", "10/05/2026", "11/05/2026"],
            "Ticker": ["VALE3", "ITSA4", "PSSA3"],
            "Tipo": ["D", "D", "D"],
            "Quantidade": ["10", "12", "30"],
            "Valor Recebido": ["58,42", "11,90", "28,33"],
        }
    )
    return _build_sheets_payload(df)


def _get_ocr_engine() -> Any:
    """Carrega o RapidOCR uma vez. O modelo é o mesmo no Windows, macOS e Linux."""
    global _OCR_ENGINE
    if _OCR_ENGINE is not None:
        return _OCR_ENGINE

    from rapidocr import RapidOCR

    # pt é um modelo de reconhecimento do PP-OCRv6, o mesmo binário em qualquer sistema.
    _OCR_ENGINE = RapidOCR(params={"Rec.lang_type": "pt"})
    return _OCR_ENGINE


def _quad_to_normalized_bbox(box: Any, width: int, height: int) -> List[float]:
    """Converte um quadrilátero em pixels (origem no topo) para [x, y, w, h] normalizado.

    A origem de y fica no canto inferior esquerdo, no mesmo formato usado pela ordenação
    de leitura (topo da imagem primeiro, depois da esquerda para a direita).
    """
    points = list(box)
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    safe_width = max(float(width), 1.0)
    safe_height = max(float(height), 1.0)
    x = x_min / safe_width
    w = (x_max - x_min) / safe_width
    h = (y_max - y_min) / safe_height
    y = 1.0 - (y_max / safe_height)
    return [x, y, w, h]


def _iter_ocr_detections(output: Any):
    """Normaliza a saída do RapidOCR (objeto novo ou tupla antiga) em texto, score e caixa."""
    if output is None:
        return

    if isinstance(output, tuple) and output and isinstance(output[0], list):
        for item in output[0]:
            if not item or len(item) < 3:
                continue
            yield str(item[1]), float(item[2]), item[0]
        return

    texts = getattr(output, "txts", None) or ()
    scores = getattr(output, "scores", None) or ()
    boxes = getattr(output, "boxes", None)
    if boxes is None:
        return
    for text, score, box in zip(texts, scores, boxes):
        yield str(text), float(score), box


def _ocr_recognize(image: Image.Image) -> List[tuple]:
    """Lê o texto da imagem e devolve (texto, confiança, bbox normalizado)."""
    engine = _get_ocr_engine()
    rgb = image.convert("RGB")
    encoded = BytesIO()
    rgb.save(encoded, format="PNG")
    output = engine(encoded.getvalue())

    detections = []
    for text, score, box in _iter_ocr_detections(output):
        cleaned = text.strip()
        if not cleaned:
            continue
        detections.append((cleaned, score, _quad_to_normalized_bbox(box, rgb.width, rgb.height)))
    return detections


def _process_image_content(image_bytes: bytes, payment_date: Optional[str]) -> Dict[str, Any]:
    try:
        image = Image.open(BytesIO(image_bytes))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Imagem inválida: {exc}") from exc

    try:
        results = _ocr_recognize(image)
        try:
            results = sorted(results, key=lambda r: (-(r[2][1] + r[2][3]), r[2][0]))
        except Exception:
            pass
        ocr_text = "\n".join(text for text, _conf, _bbox in results)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Falha no OCR da imagem: {exc}") from exc

    df = _extract_dividend_rows_from_ocr_text(ocr_text, payment_date or "")
    return _build_sheets_payload(df)


HTML_PAGE = """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Extrator de Notas e Dividendos</title>
  <style>
    :root {
      --bg: #07111f;
      --bg-2: #0d1b2a;
      --panel: rgba(15, 28, 44, 0.78);
      --panel-strong: #13263b;
      --line: rgba(255, 255, 255, 0.10);
      --text: #edf5ff;
      --muted: #9db0c6;
      --accent: #7dd3fc;
      --accent-2: #34d399;
      --warn: #fbbf24;
      --shadow: 0 24px 80px rgba(0, 0, 0, 0.35);
      --radius: 24px;
    }

    * { box-sizing: border-box; }
    html, body { min-height: 100%; }
    body {
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", "Helvetica Neue", sans-serif;
      background:
        radial-gradient(circle at top left, rgba(125, 211, 252, 0.20), transparent 34%),
        radial-gradient(circle at 80% 20%, rgba(52, 211, 153, 0.16), transparent 28%),
        linear-gradient(180deg, var(--bg) 0%, var(--bg-2) 100%);
      color: var(--text);
    }

    .shell {
      max-width: 1280px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }

    .server-footer {
      margin-top: 28px;
      color: var(--muted);
      font-size: 0.92rem;
      text-align: center;
    }

    .server-footer time {
      color: var(--text);
      font-variant-numeric: tabular-nums;
    }

    .hero {
      display: grid;
      grid-template-columns: 1.4fr 0.9fr;
      gap: 20px;
      align-items: stretch;
    }

    .card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      backdrop-filter: blur(18px);
    }

    .hero-copy { padding: 32px; }
    .eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 12px;
      border-radius: 999px;
      background: rgba(125, 211, 252, 0.12);
      border: 1px solid rgba(125, 211, 252, 0.22);
      color: var(--accent);
      font-size: 0.82rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    h1 {
      margin: 18px 0 12px;
      font-size: clamp(2.4rem, 5vw, 4.4rem);
      line-height: 0.95;
      letter-spacing: -0.04em;
    }

    .lede {
      margin: 0;
      max-width: 60ch;
      color: var(--muted);
      font-size: 1.05rem;
      line-height: 1.7;
    }

    .hero-stats {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
      margin-top: 28px;
    }

    .stat {
      padding: 16px;
      border-radius: 18px;
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .stat strong {
      display: block;
      font-size: 1.35rem;
      margin-bottom: 6px;
    }

    .stat span { color: var(--muted); font-size: 0.9rem; }

    .status-panel { padding: 24px; display: grid; gap: 14px; }
    .status-title {
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
      margin: 0;
      font-size: 1rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em;
    }

    .status-box {
      min-height: 220px;
      padding: 20px;
      border-radius: 20px;
      background: linear-gradient(180deg, rgba(9, 17, 30, 0.95), rgba(15, 28, 44, 0.90));
      border: 1px solid rgba(255, 255, 255, 0.08);
      display: grid;
      align-content: start;
      gap: 14px;
    }

    .progress-wrap {
      display: grid;
      gap: 8px;
      margin-top: 2px;
    }

    .progress-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      color: var(--muted);
      font-size: 0.88rem;
    }

    .progress-time {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      color: #c7d7ea;
      font-size: 0.82rem;
    }

    .progress-track {
      width: 100%;
      height: 10px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.12);
      overflow: hidden;
    }

    .progress-bar {
      width: 0%;
      height: 100%;
      background: linear-gradient(90deg, #38bdf8 0%, #34d399 100%);
      transition: width 240ms ease;
    }

    .status-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 10px 12px;
      border-radius: 999px;
      background: rgba(52, 211, 153, 0.12);
      color: #9ef0cc;
      border: 1px solid rgba(52, 211, 153, 0.25);
      width: fit-content;
    }

    .pulse {
      width: 9px; height: 9px; border-radius: 50%; background: var(--accent-2);
      box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.65);
      animation: pulse 1.6s infinite;
    }

    @keyframes pulse {
      0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.55); }
      70% { box-shadow: 0 0 0 14px rgba(52, 211, 153, 0); }
      100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
    }

    .controls {
      margin-top: 20px;
      display: grid;
      grid-template-columns: 1fr 1fr 1fr 1fr auto;
      gap: 12px;
      align-items: end;
    }

    .process-actions {
      display: grid;
      gap: 10px;
      align-self: end;
    }

    label { display: block; font-size: 0.84rem; color: var(--muted); margin-bottom: 8px; }
    input, select, button {
      width: 100%;
      padding: 14px 16px;
      border-radius: 14px;
      border: 1px solid rgba(255, 255, 255, 0.10);
      background: rgba(7, 17, 31, 0.72);
      color: var(--text);
      font: inherit;
    }

    input::placeholder { color: #7890a8; }
    input:focus, select:focus, button:focus { outline: 2px solid rgba(125, 211, 252, 0.34); outline-offset: 2px; }

    .dropzone {
      position: relative;
      padding: 28px;
      margin-top: 18px;
      border-radius: 24px;
      border: 1.5px dashed rgba(125, 211, 252, 0.30);
      background: linear-gradient(180deg, rgba(16, 29, 46, 0.72), rgba(10, 19, 32, 0.92));
      transition: 180ms ease;
    }

    .dropzone.dragover {
      border-color: rgba(125, 211, 252, 0.70);
      transform: translateY(-2px);
      background: linear-gradient(180deg, rgba(18, 37, 56, 0.90), rgba(10, 19, 32, 0.95));
    }

    .dropzone strong { display: block; font-size: 1.25rem; margin-bottom: 8px; }
    .dropzone p { margin: 0; color: var(--muted); line-height: 1.6; }
    .file-count { margin-top: 14px; color: var(--accent); font-size: 0.92rem; }
    .file-input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }

    .actions {
      display: flex;
      gap: 12px;
      margin-top: 20px;
      flex-wrap: wrap;
    }

    .primary, .secondary, .danger, .reboot {
      width: auto;
      padding-inline: 20px;
      font-weight: 700;
      cursor: pointer;
      transition: transform 150ms ease, box-shadow 150ms ease, background 150ms ease;
    }

    .primary {
      border: 0;
      background: linear-gradient(135deg, #38bdf8 0%, #34d399 100%);
      color: #03121d;
      box-shadow: 0 14px 32px rgba(56, 189, 248, 0.22);
    }

    .secondary {
      background: rgba(255, 255, 255, 0.03);
    }

    .danger {
      border: 1px solid rgba(248, 113, 113, 0.55);
      background: linear-gradient(135deg, rgba(220, 38, 38, 0.92) 0%, rgba(185, 28, 28, 0.92) 100%);
      color: #ffe9e9;
      box-shadow: 0 12px 26px rgba(185, 28, 28, 0.30);
    }

    .reboot {
      border: 1px solid rgba(56, 189, 248, 0.55);
      background: linear-gradient(135deg, rgba(14, 116, 144, 0.95) 0%, rgba(15, 118, 110, 0.95) 100%);
      color: #e0f2fe;
      box-shadow: 0 12px 26px rgba(14, 116, 144, 0.28);
    }

    .primary:hover, .secondary:hover, .danger:hover, .reboot:hover { transform: translateY(-1px); }
    .primary:disabled, .secondary:disabled, .danger:disabled, .reboot:disabled { cursor: not-allowed; opacity: 0.55; transform: none; }

    .results {
      margin-top: 22px;
      display: grid;
      gap: 18px;
    }

    .results-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
    }

    .result-card {
      padding: 18px;
      border-radius: 18px;
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.08);
    }

    .result-card span { display: block; color: var(--muted); font-size: 0.84rem; margin-bottom: 8px; }
    .result-card strong { font-size: 1.35rem; }

    .table-wrap {
      overflow: auto;
      border-radius: 20px;
      border: 1px solid rgba(255, 255, 255, 0.08);
      background: rgba(5, 12, 22, 0.86);
    }

    table {
      width: 100%;
      border-collapse: collapse;
      min-width: 780px;
    }

    thead th {
      position: sticky; top: 0;
      background: rgba(13, 24, 39, 0.96);
      color: #cfe7ff;
      text-align: left;
      font-size: 0.83rem;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      padding: 14px 16px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    tbody td {
      padding: 13px 16px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.06);
      color: #e8f2ff;
      vertical-align: top;
    }

    tbody tr:hover { background: rgba(125, 211, 252, 0.05); }

    .message {
      padding: 14px 16px;
      border-radius: 16px;
      background: rgba(251, 191, 36, 0.10);
      color: #ffe8ac;
      border: 1px solid rgba(251, 191, 36, 0.20);
      white-space: pre-wrap;
    }

    .error {
      background: rgba(248, 113, 113, 0.12);
      color: #ffd1d1;
      border-color: rgba(248, 113, 113, 0.25);
    }

    .hidden { display: none; }

    .tabs {
      display: flex;
      gap: 10px;
      margin-bottom: 18px;
    }

    .tab { width: auto; cursor: pointer; }

    .tab.active {
      background: rgba(125, 211, 252, 0.18);
      border-color: rgba(125, 211, 252, 0.45);
      color: #e8f6ff;
    }

    .mode-switch {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }

    .mode-card {
      display: grid;
      gap: 6px;
      padding: 16px;
      border-radius: 18px;
      border: 1px solid rgba(255, 255, 255, 0.10);
      background: rgba(255, 255, 255, 0.04);
      cursor: pointer;
    }

    .mode-card.active {
      border-color: rgba(125, 211, 252, 0.45);
      background: rgba(125, 211, 252, 0.10);
    }

    .mode-card input { width: auto; }
    .mode-card span { color: var(--muted); line-height: 1.5; }

    .notes-filters {
      margin-top: 16px;
      display: grid;
      grid-template-columns: 1fr 1fr 1fr auto;
      gap: 12px;
      align-items: end;
    }

    .flag-row {
      display: flex;
      gap: 10px;
      align-items: center;
      margin-top: 14px;
    }

    .flag-row input { width: auto; }
    .flag-row span { color: var(--muted); line-height: 1.45; }

    .workers-panel { margin-top: 12px; }
    .workers-title { display: flex; justify-content: space-between; gap: 8px; font-size: 13px; color: var(--muted); }
    .workers-list { list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 4px; }
    .workers-list li { font-size: 13px; padding: 4px 8px; border-radius: 6px; border: 1px solid var(--border, rgba(128,128,128,.3)); overflow-wrap: anywhere; }

    a.primary {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      text-decoration: none;
      width: auto;
    }

    a.primary.hidden { display: none; }

    .stop-dialog {
      max-width: 440px;
      padding: 24px;
      border-radius: var(--radius);
      border: 1px solid var(--line);
      background: var(--panel-strong);
      color: var(--text);
      box-shadow: var(--shadow);
    }
    .stop-dialog::backdrop { background: rgba(0, 0, 0, 0.6); }
    .stop-dialog h2 { margin: 0 0 12px; font-size: 1.2rem; }
    .stop-dialog p { margin: 0 0 18px; color: var(--muted); line-height: 1.5; }
    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }

    @media (max-width: 1080px) {
      .hero, .controls, .results-grid, .mode-switch, .notes-filters { grid-template-columns: 1fr; }
      .progress-time { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main class="shell">
    <div class="tabs" role="tablist">
      <button id="tab-notas" class="tab active" type="button" role="tab" aria-selected="true">Notas de corretagem</button>
      <button id="tab-dividendos" class="tab" type="button" role="tab" aria-selected="false">Extrato de dividendos</button>
    </div>

    <div id="panel-dividendos" class="hidden">
    <section class="hero">
      <div class="card hero-copy">
        <div class="eyebrow">Imagem do extrato de dividendos</div>
        <h1>Extrator de Dividendos</h1>
        <p class="lede">
          Selecione, arraste ou cole uma imagem do extrato da conta de investimentos para extrair
          Data, Ticker, Tipo da Operação, Quantidade de Cotas e Valor Recebido em formato pronto
          para colar no Google Sheets.
        </p>

        <div class="hero-stats">
          <div class="stat"><strong>Imagem</strong><span>Upload, drag and drop ou Ctrl/Cmd+V</span></div>
          <div class="stat"><strong>Preview</strong><span>Linhas extraídas para conferência</span></div>
          <div class="stat"><strong>Copiar</strong><span>Texto tabulado para Google Sheets</span></div>
        </div>
      </div>

      <aside class="card status-panel">
        <p class="status-title"><span>Processamento</span><span id="queue-state">Pronto</span></p>
        <div class="status-box">
          <div class="status-pill"><span class="pulse"></span><span id="status-label">Aguardando imagem</span></div>
          <div id="progress-wrap" class="progress-wrap hidden">
            <div class="progress-meta">
              <span id="progress-count">0 / 0 arquivos</span>
              <span id="progress-percent">0%</span>
            </div>
            <div class="progress-track">
              <div id="progress-bar" class="progress-bar"></div>
            </div>
            <div class="progress-time">
              <span id="progress-elapsed">Tempo decorrido: 00:00</span>
              <span id="progress-eta">Tempo restante estimado: --:--</span>
            </div>
          </div>
          <div id="status-message" class="message">Selecione ou cole uma imagem e clique em processar.</div>
          <div id="image-stop-announcer" class="sr-only" role="status" data-testid="image-stop-announcer"></div>
          <div id="download-slot" class="hidden"></div>
        </div>
      </aside>
    </section>

    <section class="card" style="margin-top: 20px; padding: 24px;">
      <form id="upload-form">
        <div id="dropzone" class="dropzone">
          <strong>Solte aqui uma imagem do extrato</strong>
          <p>Você também pode clicar para escolher uma imagem ou colar com Ctrl/Cmd+V.</p>
          <div id="file-count" class="file-count">Nenhuma imagem selecionada.</div>
          <input class="file-input" id="files" name="files" type="file" accept="image/*" />
        </div>

        <div class="controls">
          <div>
            <label for="payment-date">Data de recebimento (opcional)</label>
            <input id="payment-date" name="payment_date" type="text" placeholder="Ex.: 15/05/2026" />
          </div>
          <div class="process-actions">
            <button id="process-button" class="primary" type="submit">Processar imagem</button>
            <button id="image-stop-button" class="secondary hidden" type="button" data-testid="image-stop-button">Interromper processamento</button>
          </div>
        </div>

        <div class="actions">
          <button id="clear-button" class="secondary" type="button">Limpar seleção</button>
          <button id="copy-button" class="primary" type="button">Copiar para Google Sheets</button>
          <button id="scroll-button" class="secondary" type="button">Ver preview</button>
          <button id="reboot-button" class="reboot" type="button">Reiniciar aplicação</button>
          <button id="shutdown-button" class="danger" type="button">Encerrar aplicação</button>
        </div>
      </form>
    </section>

    <div id="image-previous-label" class="message hidden" style="margin-top: 20px;" data-testid="image-previous-label"></div>

    <section id="results" class="results hidden">
      <div class="results-grid">
        <div class="result-card"><span>Registros extraídos</span><strong id="metric-records">0</strong></div>
        <div class="result-card"><span>Imagem enviada</span><strong id="metric-files">0</strong></div>
        <div class="result-card"><span>Formato exportado</span><strong id="metric-format">-</strong></div>
        <div class="result-card"><span>Arquivo gerado</span><strong id="metric-file">-</strong></div>
      </div>

      <div class="card" style="padding: 18px;">
        <div id="table-message" class="message hidden"></div>
        <div id="sheets-block" class="message hidden"></div>
        <div class="table-wrap">
          <table id="preview-table">
            <thead></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </section>
    </div>

    <div id="panel-notas">
      <section class="hero">
        <div class="card hero-copy">
          <div class="eyebrow">PDFs e ZIPs de negociação</div>
          <h1>Notas de Corretagem</h1>
          <p class="lede">
            Processe as notas que já estão na pasta de entrada, como na linha de comando,
            ou envie um ou mais PDFs e ZIPs. O resultado aparece na tela, pode ser copiado
            para o Google Sheets e baixado como planilha.
          </p>
          <div class="hero-stats">
            <div class="stat"><strong>Pasta</strong><span>Mesma entrada usada pela CLI</span></div>
            <div class="stat"><strong>Envio</strong><span>Drag and drop de um ou mais arquivos</span></div>
            <div class="stat"><strong>Planilha</strong><span>Preview, cópia e download</span></div>
          </div>
        </div>
        <aside class="card status-panel">
          <p class="status-title"><span>Processamento</span><span id="notes-queue-state">Pronto</span></p>
          <div class="status-box">
            <div class="status-pill"><span class="pulse"></span><span id="notes-status-label">Aguardando notas</span></div>
            <div id="notes-progress-wrap" class="progress-wrap hidden">
              <div class="progress-meta">
                <span id="notes-progress-count">0 / 0 arquivos</span>
                <span id="notes-progress-percent">0%</span>
              </div>
              <div class="progress-track">
                <div id="notes-progress-bar" class="progress-bar"></div>
              </div>
              <div class="progress-time">
                <span id="notes-progress-elapsed">Tempo decorrido: 00:00</span>
                <span id="notes-progress-eta">Tempo restante estimado: --:--</span>
              </div>
            </div>
            <div id="notes-workers" class="workers-panel hidden">
              <div class="workers-title"><span id="notes-workers-count">0 instâncias</span><span id="notes-workers-active">0 arquivos em processamento</span></div>
              <ul id="notes-workers-list" class="workers-list"></ul>
            </div>
            <div id="notes-status-message" class="message">Escolha a pasta de entrada ou envie arquivos para processar.</div>
            <div id="notes-stop-announcer" class="sr-only" role="status" data-testid="notes-stop-announcer"></div>
          </div>
        </aside>
      </section>

      <section class="card" style="margin-top: 20px; padding: 24px;">
        <form id="notes-form">
          <div class="mode-switch">
            <label id="notes-mode-input" class="mode-card active">
              <input type="radio" name="notes-source" value="input" checked />
              <strong>Pasta de entrada</strong>
              <span id="notes-input-summary">Consultando a pasta configurada...</span>
            </label>
            <label id="notes-mode-upload" class="mode-card">
              <input type="radio" name="notes-source" value="upload" />
              <strong>Enviar arquivos</strong>
              <span>Arraste um ou mais PDFs/ZIPs, ou clique para escolher.</span>
            </label>
          </div>

          <div id="notes-dropzone" class="dropzone hidden">
            <strong>Solte aqui PDFs ou ZIPs das notas</strong>
            <p>Vários arquivos de uma vez. Também é possível clicar e escolher no computador.</p>
            <div id="notes-file-count" class="file-count">Nenhum arquivo selecionado.</div>
            <input class="file-input" id="notes-files" type="file" accept=".pdf,.zip,application/pdf,application/zip" multiple />
          </div>

          <div class="notes-filters">
            <div>
              <label for="notes-year">Ano (opcional)</label>
              <input id="notes-year" type="number" min="1990" max="2100" placeholder="Ex.: 2024" />
            </div>
            <div>
              <label for="notes-ticker">Ticker (opcional)</label>
              <input id="notes-ticker" type="text" placeholder="Ex.: PSSA3" />
            </div>
            <div>
              <label for="notes-sort">Ordem dos arquivos</label>
              <select id="notes-sort">
                <option value="name">Nome</option>
                <option value="mtime">Data de modificação</option>
                <option value="ctime">Data de criação</option>
              </select>
            </div>
            <div class="process-actions">
              <button id="notes-process-button" class="primary" type="submit">Processar notas</button>
              <button id="notes-stop-button" class="secondary hidden" type="button" data-testid="notes-stop-button">Interromper processamento</button>
            </div>
          </div>

          <label class="flag-row" for="notes-orchestration">
            <input id="notes-orchestration" type="checkbox" __ORCHESTRATION_CHECKED__ />
            <span>Processamento paralelo: um worker por PDF e reconciliação das datas só no fim. Desmarcado, o laço sequencial.</span>
          </label>

          <div class="actions">
            <button id="notes-clear-button" class="secondary" type="button">Limpar</button>
            <button id="notes-reboot-button" class="reboot" type="button">Reiniciar aplicação</button>
            <button id="notes-shutdown-button" class="danger" type="button">Encerrar aplicação</button>
          </div>
        </form>
      </section>

      <div id="notes-previous-label" class="message hidden" style="margin-top: 20px;" data-testid="notes-previous-label"></div>

      <section id="notes-results" class="results hidden">
        <div class="results-grid">
          <div class="result-card"><span>Registros extraídos</span><strong id="notes-metric-records">0</strong></div>
          <div class="result-card"><span>Arquivos considerados</span><strong id="notes-metric-files">0</strong></div>
          <div class="result-card"><span>Formato do download</span><strong id="notes-metric-format">XLSX</strong></div>
          <div class="result-card"><span>Arquivo gerado</span><strong id="notes-metric-file">-</strong></div>
        </div>
        <div class="card" style="padding: 18px;">
          <div id="notes-table-message" class="message hidden"></div>
          <div id="notes-result-actions" class="actions">
            <button id="notes-copy-button" class="primary" type="button" data-testid="notes-copy-filtered">Copiar linhas filtradas</button>
            <button id="notes-copy-all-button" class="primary" type="button" data-testid="notes-copy-all">Copiar todas as operações</button>
            <a id="notes-download" class="primary hidden" href="#">Baixar planilha</a>
          </div>
          <div id="notes-copy-message" class="message hidden" role="status"></div>
          <div class="actions" style="justify-content: space-between; margin-bottom: 12px;">
            <label for="notes-page-size">Linhas por página
              <input id="notes-page-size" type="number" min="1" max="1000" step="1" value="25"
                     data-testid="notes-page-size" style="width: 90px;" />
            </label>
            <div class="actions" style="margin: 0;">
              <button id="notes-page-first" class="secondary" type="button" data-testid="notes-page-first">Primeira</button>
              <button id="notes-page-prev" class="secondary" type="button" data-testid="notes-page-prev">Anterior</button>
              <span id="notes-page-info" data-testid="notes-page-info">Página 1 de 1</span>
              <button id="notes-page-next" class="secondary" type="button" data-testid="notes-page-next">Próxima</button>
              <button id="notes-page-last" class="secondary" type="button" data-testid="notes-page-last">Última</button>
            </div>
          </div>
          <div class="table-wrap">
            <table id="notes-preview-table">
              <thead></thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </section>
    </div>

    <!-- Os diálogos ficam fora das abas: abrem a partir de qualquer uma delas. -->
    <dialog id="notes-stop-dialog" class="stop-dialog" data-testid="notes-stop-dialog"
            aria-labelledby="notes-stop-title" aria-describedby="notes-stop-description">
      <h2 id="notes-stop-title">Interromper o processamento?</h2>
      <p id="notes-stop-description">Os resultados parciais serão descartados. O arquivo em leitura termina antes de parar.</p>
      <div class="actions">
        <button id="notes-stop-continue" class="secondary" type="button" autofocus data-testid="notes-stop-continue">Continuar processando</button>
        <button id="notes-stop-confirm" class="danger" type="button" data-testid="notes-stop-confirm">Interromper processamento</button>
      </div>
    </dialog>
    <dialog id="system-dialog" class="stop-dialog" data-testid="system-dialog"
            aria-labelledby="system-dialog-title" aria-describedby="system-dialog-description">
      <h2 id="system-dialog-title">Há um processamento em andamento</h2>
      <p id="system-dialog-description"></p>
      <div class="actions">
        <button id="system-dialog-continue" class="secondary" type="button" autofocus data-testid="system-dialog-continue">Continuar processando</button>
        <button id="system-dialog-confirm" class="danger" type="button" data-testid="system-dialog-confirm"></button>
      </div>
    </dialog>

    <footer class="server-footer">Servidor iniciado em <time id="server-started-at">__SERVER_STARTED_AT__</time></footer>
  </main>

  <script>
    const form = document.getElementById('upload-form');
    const fileInput = document.getElementById('files');
    const dropzone = document.getElementById('dropzone');
    const fileCount = document.getElementById('file-count');
    const statusLabel = document.getElementById('status-label');
    const statusMessage = document.getElementById('status-message');
    const queueState = document.getElementById('queue-state');
    const processButton = document.getElementById('process-button');
    const clearButton = document.getElementById('clear-button');
    const scrollButton = document.getElementById('scroll-button');
    const copyButton = document.getElementById('copy-button');
    const shutdownButton = document.getElementById('shutdown-button');
    const rebootButton = document.getElementById('reboot-button');
    const results = document.getElementById('results');
    const downloadSlot = document.getElementById('download-slot');
    const tableMessage = document.getElementById('table-message');
    const sheetsBlock = document.getElementById('sheets-block');
    const previewTable = document.getElementById('preview-table');
    const previewHead = previewTable.querySelector('thead');
    const previewBody = previewTable.querySelector('tbody');
    const progressWrap = document.getElementById('progress-wrap');
    const progressCount = document.getElementById('progress-count');
    const progressPercent = document.getElementById('progress-percent');
    const progressBar = document.getElementById('progress-bar');
    const progressElapsed = document.getElementById('progress-elapsed');
    const progressEta = document.getElementById('progress-eta');
    let processingStartMs = null;
    let lastProgressSnapshot = { processed: 0, total: 0 };
    let lastSheetsText = '';
    let imageVisibleResult = null;
    const imagePreviousLabel = document.getElementById('image-previous-label');

    const metrics = {
      records: document.getElementById('metric-records'),
      files: document.getElementById('metric-files'),
      format: document.getElementById('metric-format'),
      file: document.getElementById('metric-file'),
    };

    function setStatus(title, message, state = 'Pronto') {
      statusLabel.textContent = title;
      statusMessage.textContent = message;
      queueState.textContent = state;
    }

    function resetProgress() {
      progressWrap.classList.add('hidden');
      progressCount.textContent = '0 / 0 arquivos';
      progressPercent.textContent = '0%';
      progressBar.style.width = '0%';
      progressElapsed.textContent = 'Tempo decorrido: 00:00';
      progressEta.textContent = 'Tempo restante estimado: --:--';
      lastProgressSnapshot = { processed: 0, total: 0 };
    }

    function formatDuration(totalSeconds) {
      const safeSeconds = Math.max(0, Math.floor(totalSeconds || 0));
      const hours = Math.floor(safeSeconds / 3600);
      const minutes = Math.floor((safeSeconds % 3600) / 60);
      const seconds = safeSeconds % 60;

      const mm = String(minutes).padStart(2, '0');
      const ss = String(seconds).padStart(2, '0');
      if (hours > 0) {
        return `${String(hours).padStart(2, '0')}:${mm}:${ss}`;
      }
      return `${mm}:${ss}`;
    }

    function updateTimeEstimate(processed, total) {
      if (!processingStartMs) {
        progressElapsed.textContent = 'Tempo decorrido: 00:00';
        progressEta.textContent = 'Tempo restante estimado: --:--';
        return;
      }

      const elapsedSeconds = Math.max(0, (Date.now() - processingStartMs) / 1000);
      progressElapsed.textContent = `Tempo decorrido: ${formatDuration(elapsedSeconds)}`;

      const safeTotal = Math.max(0, Number(total) || 0);
      const safeProcessed = Math.max(0, Number(processed) || 0);
      if (safeTotal === 0 || safeProcessed <= 0) {
        progressEta.textContent = 'Tempo restante estimado: --:--';
        return;
      }

      if (safeProcessed >= safeTotal) {
        progressEta.textContent = 'Tempo restante estimado: 00:00';
        return;
      }

      const filesPerSecond = safeProcessed / Math.max(elapsedSeconds, 0.001);
      const remainingFiles = safeTotal - safeProcessed;
      const etaSeconds = remainingFiles / Math.max(filesPerSecond, 0.001);
      progressEta.textContent = `Tempo restante estimado: ${formatDuration(etaSeconds)}`;
    }

    function updateProgress(processed, total, fileName = '') {
      if (!total || total < 1) {
        resetProgress();
        return;
      }

      if (!processingStartMs) {
        processingStartMs = Date.now();
      }

      const safeProcessed = Math.max(0, Math.min(processed, total));
      const percent = Math.round((safeProcessed / total) * 100);
      progressWrap.classList.remove('hidden');
      progressCount.textContent = `${safeProcessed} / ${total} arquivos`;
      progressPercent.textContent = `${percent}%`;
      progressBar.style.width = `${percent}%`;
      lastProgressSnapshot = { processed: safeProcessed, total };
      updateTimeEstimate(safeProcessed, total);
    }

    function refreshFileCount() {
      const files = fileInput.files;
      fileCount.textContent = files && files.length
        ? `${files.length} imagem(ns) selecionada(s): ${Array.from(files).map((file) => file.name).join(', ')}`
        : 'Nenhuma imagem selecionada.';
    }

    function clearPreview() {
      previewHead.innerHTML = '';
      previewBody.innerHTML = '';
      tableMessage.classList.add('hidden');
      tableMessage.textContent = '';
      sheetsBlock.classList.add('hidden');
      sheetsBlock.textContent = '';
      downloadSlot.classList.add('hidden');
      downloadSlot.innerHTML = '';
      results.classList.add('hidden');
      metrics.records.textContent = '0';
      metrics.files.textContent = '0';
      metrics.format.textContent = '-';
      metrics.file.textContent = '-';
      imageVisibleResult = null;
      lastSheetsText = '';
      imagePreviousLabel.classList.add('hidden');
      imagePreviousLabel.textContent = '';
    }

    function renderPreview(payload) {
      previewHead.innerHTML = '';
      previewBody.innerHTML = '';

      const columns = payload.columns && payload.columns.length
        ? payload.columns
        : (payload.preview_rows[0] ? Object.keys(payload.preview_rows[0]) : []);

      if (!columns.length) {
        tableMessage.textContent = 'Nenhuma linha disponível para visualização.';
        tableMessage.classList.remove('hidden');
        return;
      }

      const headRow = document.createElement('tr');
      columns.forEach((column) => {
        const th = document.createElement('th');
        th.textContent = column;
        headRow.appendChild(th);
      });
      previewHead.appendChild(headRow);

      payload.preview_rows.forEach((row) => {
        const tr = document.createElement('tr');
        columns.forEach((column) => {
          const td = document.createElement('td');
          const value = row[column];
          td.textContent = value === null || value === undefined ? '' : String(value);
          tr.appendChild(td);
        });
        previewBody.appendChild(tr);
      });
    }

    function buildSheetsText(payload) {
      const rows = payload.preview_rows || [];
      if (!rows.length) {
        return '';
      }
      const columns = ['Data', 'Ticker', 'Tipo', 'Quantidade', 'Valor Recebido'];
      const lines = [columns.join('\\t')];
      rows.forEach((row) => {
        lines.push(columns.map((column) => {
          const value = row[column];
          return value === null || value === undefined ? '' : String(value);
        }).join('\\t'));
      });
      return lines.join('\\n');
    }

    async function copySheetsText() {
      if (!lastSheetsText) {
        setStatus('Sem dados', 'Faça o processamento antes de copiar para o Google Sheets.', 'Atenção');
        return;
      }

      try {
        await navigator.clipboard.writeText(lastSheetsText);
        setStatus('Copiado', 'Dados copiados no formato tabulado para colar no Google Sheets.', 'Pronto');
      } catch (error) {
        setStatus('Erro', 'Não foi possível copiar automaticamente. Use o texto exibido na tela.', 'Falha');
      }
    }

    function imageShowResult(result) {
      const payload = result || {};
      imageVisibleResult = payload;
      results.classList.remove('hidden');
      metrics.records.textContent = String(payload.records_extracted || 0);
      metrics.files.textContent = '1';
      metrics.format.textContent = 'SHEETS';
      metrics.file.textContent = '-';

      renderPreview({ ...payload, preview_rows: payload.preview_rows || [] });
      lastSheetsText = payload.records_extracted === 0
        ? ''
        : (payload.sheets_text || buildSheetsText(payload));
      if (lastSheetsText) {
        sheetsBlock.textContent = lastSheetsText;
        sheetsBlock.classList.remove('hidden');
      }
      if (payload.records_extracted === 0) {
        tableMessage.textContent = 'Nenhum lançamento encontrado na imagem.';
        tableMessage.classList.remove('hidden');
      }
    }

    async function waitForNewInstance(previousBootId) {
      const deadline = Date.now() + 30000;
      while (Date.now() < deadline) {
        await new Promise((resolve) => setTimeout(resolve, 700));
        try {
          const probe = await fetch('/api/system/health', { cache: 'no-store' });
          if (!probe.ok) {
            continue;
          }
          const body = await probe.json();
          if (body.boot_id && body.boot_id !== previousBootId) {
            window.location.reload();
            return;
          }
        } catch (error) {
          // O processo antigo já saiu, ou o novo ainda não está escutando.
        }
      }
      throw new Error('A nova instância não respondeu a tempo. Verifique a janela do servidor.');
    }

    function attemptWindowClose() {
      setTimeout(() => {
        window.open('', '_self');
        window.close();
      }, 350);
    }

    fileInput.addEventListener('change', refreshFileCount);

    ['dragenter', 'dragover'].forEach((eventName) => {
      dropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropzone.classList.add('dragover');
      });
    });

    ['dragleave', 'drop'].forEach((eventName) => {
      dropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropzone.classList.remove('dragover');
      });
    });

    dropzone.addEventListener('drop', (event) => {
      const dropped = Array.from(event.dataTransfer.files || []).filter((file) => file.type.startsWith('image/'));
      if (!dropped.length) {
        return;
      }

      const dataTransfer = new DataTransfer();
      dropped.forEach((file) => dataTransfer.items.add(file));
      fileInput.files = dataTransfer.files;
      refreshFileCount();
    });

    document.addEventListener('paste', (event) => {
      if (document.getElementById('panel-dividendos').classList.contains('hidden')) {
        return;
      }
      const items = Array.from((event.clipboardData && event.clipboardData.items) || []);
      const imageItems = items.filter((item) => item.type.startsWith('image/'));
      if (!imageItems.length) {
        return;
      }

      const dataTransfer = new DataTransfer();
      imageItems.forEach((item, index) => {
        const file = item.getAsFile();
        if (!file) {
          return;
        }
        const ext = (file.type.split('/')[1] || 'png').replace(/[^a-z0-9]/gi, '');
        const safeFile = new File([file], `clipboard_${Date.now()}_${index}.${ext}`, { type: file.type });
        dataTransfer.items.add(safeFile);
      });

      if (dataTransfer.files.length > 0) {
        fileInput.files = dataTransfer.files;
        refreshFileCount();
        if (!activeJob) {
          setStatus('Imagem colada', 'Imagem capturada do clipboard. Clique em processar.', 'Pronto');
        }
      }
    });

    clearButton.addEventListener('click', () => {
      fileInput.value = '';
      refreshFileCount();
      clearPreview();
      lastSheetsText = '';
      setStatus('Aguardando imagem', 'Selecione ou cole uma imagem e clique em processar.', 'Pronto');
    });

    scrollButton.addEventListener('click', () => {
      results.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });

    copyButton.addEventListener('click', copySheetsText);

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const files = fileInput.files;
      if (!files || !files.length) {
        setStatus('Seleção vazia', 'Adicione ao menos uma imagem para continuar.', 'Atenção');
        return;
      }
      if (activeJob || startingJob || systemAction) {
        return;
      }

      const formData = new FormData();
      formData.append('file', files[0]);
      const paymentDate = document.getElementById('payment-date').value.trim();
      if (paymentDate) {
        formData.append('payment_date', paymentDate);
      }

      startingJob = true;
      refreshControls();
      try {
        // Outra janela pode ter começado um processamento (BR2.3).
        if (await adoptCurrent()) {
          return;
        }
        const response = await fetch('/api/process-image/start', { method: 'POST', body: formData });
        const started = await response.json();
        if (!response.ok) {
          if (response.status === 409 && await adoptCurrent()) {
            return;
          }
          throw new Error(started.detail || started.message || 'Falha ao processar imagem.');
        }
        const previous = imageVisibleResult;
        clearPreview();
        startingJob = false;
        await followJob('image', started.job_id, { total: 1, previous });
      } catch (error) {
        showJobFailure('image', error.message);
      } finally {
        startingJob = false;
        refreshControls();
      }
    });

    const dividendTab = document.getElementById('tab-dividendos');
    const notesTab = document.getElementById('tab-notas');
    const dividendPanel = document.getElementById('panel-dividendos');
    const notesPanel = document.getElementById('panel-notas');
    const notesForm = document.getElementById('notes-form');
    const notesFiles = document.getElementById('notes-files');
    const notesDropzone = document.getElementById('notes-dropzone');
    const notesFileCount = document.getElementById('notes-file-count');
    const notesStatusLabel = document.getElementById('notes-status-label');
    const notesStatusMessage = document.getElementById('notes-status-message');
    const notesQueueState = document.getElementById('notes-queue-state');
    const notesProcessButton = document.getElementById('notes-process-button');
    const notesClearButton = document.getElementById('notes-clear-button');
    const notesCopyButton = document.getElementById('notes-copy-button');
    const notesCopyAllButton = document.getElementById('notes-copy-all-button');
    const notesDownload = document.getElementById('notes-download');
    const notesShutdownButton = document.getElementById('notes-shutdown-button');
    const notesRebootButton = document.getElementById('notes-reboot-button');
    const notesResults = document.getElementById('notes-results');
    const notesTableMessage = document.getElementById('notes-table-message');
    const notesCopyMessage = document.getElementById('notes-copy-message');
    const notesPreviewTable = document.getElementById('notes-preview-table');
    const notesPreviewHead = notesPreviewTable.querySelector('thead');
    const notesPreviewBody = notesPreviewTable.querySelector('tbody');
    const notesProgressWrap = document.getElementById('notes-progress-wrap');
    const notesProgressCount = document.getElementById('notes-progress-count');
    const notesProgressPercent = document.getElementById('notes-progress-percent');
    const notesProgressBar = document.getElementById('notes-progress-bar');
    const notesProgressElapsed = document.getElementById('notes-progress-elapsed');
    const notesProgressEta = document.getElementById('notes-progress-eta');
    const notesInputSummary = document.getElementById('notes-input-summary');
    const notesModeInput = document.getElementById('notes-mode-input');
    const notesModeUpload = document.getElementById('notes-mode-upload');
    const notesPageSize = document.getElementById('notes-page-size');
    const notesPageInfo = document.getElementById('notes-page-info');
    const notesPageFirst = document.getElementById('notes-page-first');
    const notesPagePrev = document.getElementById('notes-page-prev');
    const notesPageNext = document.getElementById('notes-page-next');
    const notesPageLast = document.getElementById('notes-page-last');
    const notesStopButton = document.getElementById('notes-stop-button');
    const notesStopDialog = document.getElementById('notes-stop-dialog');
    const notesStopContinue = document.getElementById('notes-stop-continue');
    const notesStopConfirm = document.getElementById('notes-stop-confirm');
    const notesStopAnnouncer = document.getElementById('notes-stop-announcer');
    const notesPreviousLabel = document.getElementById('notes-previous-label');
    const imageStopButton = document.getElementById('image-stop-button');
    const imageStopAnnouncer = document.getElementById('image-stop-announcer');
    const notesStopDescription = document.getElementById('notes-stop-description');
    const systemDialog = document.getElementById('system-dialog');
    const systemDialogDescription = document.getElementById('system-dialog-description');
    const systemDialogContinue = document.getElementById('system-dialog-continue');
    const systemDialogConfirm = document.getElementById('system-dialog-confirm');
    let notesVisibleResult = null;
    let notesAllRows = [];
    let notesColumns = [];
    let notesFilteredRows = [];
    let notesPage = 1;
    let notesPageSizeValue = 25;
    let notesProcessingStartMs = null;
    let notesElapsedTimerId = null;
    let notesProgressSnapshot = { processed: 0, total: 0 };

    function showPanel(name) {
      const notesActive = name === 'notas';
      dividendPanel.classList.toggle('hidden', notesActive);
      notesPanel.classList.toggle('hidden', !notesActive);
      dividendTab.classList.toggle('active', !notesActive);
      notesTab.classList.toggle('active', notesActive);
      dividendTab.setAttribute('aria-selected', String(!notesActive));
      notesTab.setAttribute('aria-selected', String(notesActive));
    }

    dividendTab.addEventListener('click', () => showPanel('dividendos'));
    notesTab.addEventListener('click', () => showPanel('notas'));

    function notesSetStatus(title, message, state) {
      notesStatusLabel.textContent = title;
      notesStatusMessage.textContent = message;
      if (state) {
        notesQueueState.textContent = state;
      }
    }

    function notesSource() {
      const selected = document.querySelector('input[name="notes-source"]:checked');
      return selected ? selected.value : 'input';
    }

    function refreshNotesMode() {
      const upload = notesSource() === 'upload';
      notesDropzone.classList.toggle('hidden', !upload);
      notesModeInput.classList.toggle('active', !upload);
      notesModeUpload.classList.toggle('active', upload);
    }

    function refreshNotesFileCount() {
      const files = notesFiles.files;
      notesFileCount.textContent = files && files.length
        ? `${files.length} arquivo(s): ${Array.from(files).map((file) => file.name).join(', ')}`
        : 'Nenhum arquivo selecionado.';
    }

    function notesFormatDuration(totalSeconds) {
      return formatDuration(totalSeconds);
    }

    function notesUpdateTime() {
      if (!notesProcessingStartMs) {
        notesProgressElapsed.textContent = 'Tempo decorrido: 00:00';
        notesProgressEta.textContent = 'Tempo restante estimado: --:--';
        return;
      }
      const elapsedSeconds = Math.max(0, (Date.now() - notesProcessingStartMs) / 1000);
      notesProgressElapsed.textContent = `Tempo decorrido: ${notesFormatDuration(elapsedSeconds)}`;
      const total = notesProgressSnapshot.total;
      const processed = notesProgressSnapshot.processed;
      if (!total || processed <= 0) {
        notesProgressEta.textContent = 'Tempo restante estimado: --:--';
        return;
      }
      if (processed >= total) {
        notesProgressEta.textContent = 'Tempo restante estimado: 00:00';
        return;
      }
      const etaSeconds = ((total - processed) * elapsedSeconds) / processed;
      notesProgressEta.textContent = `Tempo restante estimado: ${notesFormatDuration(etaSeconds)}`;
    }

    function notesStartTimer() {
      if (notesElapsedTimerId) {
        clearInterval(notesElapsedTimerId);
      }
      notesElapsedTimerId = setInterval(notesUpdateTime, 1000);
    }

    function notesStopTimer() {
      if (!notesElapsedTimerId) {
        return;
      }
      clearInterval(notesElapsedTimerId);
      notesElapsedTimerId = null;
    }

    function notesUpdateProgress(processed, total) {
      const safeTotal = Math.max(0, Number(total) || 0);
      const safeProcessed = Math.max(0, Math.min(Number(processed) || 0, safeTotal || Number(processed) || 0));
      notesProgressSnapshot = { processed: safeProcessed, total: safeTotal };
      if (!safeTotal) {
        notesProgressWrap.classList.add('hidden');
        return;
      }
      const percent = Math.round((Math.min(safeProcessed, safeTotal) / safeTotal) * 100);
      notesProgressWrap.classList.remove('hidden');
      notesProgressCount.textContent = `${Math.min(safeProcessed, safeTotal)} / ${safeTotal} arquivos`;
      notesProgressPercent.textContent = `${percent}%`;
      notesProgressBar.style.width = `${percent}%`;
      notesUpdateTime();
    }

    function notesRenderWorkers(payload) {
      const panel = document.getElementById('notes-workers');
      const workers = Number(payload.workers) || 0;
      const running = payload.status === 'running' || payload.status === 'cancelling';
      if (!workers || !running) {
        panel.classList.add('hidden');
        return;
      }
      const states = payload.worker_states || [];
      const active = states.filter((worker) => worker.file);
      document.getElementById('notes-workers-count').textContent = `${workers} ${workers === 1 ? 'instância' : 'instâncias'}`;
      document.getElementById('notes-workers-active').textContent = `${active.length} ${active.length === 1 ? 'arquivo' : 'arquivos'} em processamento`;
      const list = document.getElementById('notes-workers-list');
      while (list.children.length > states.length) {
        list.lastElementChild.remove();
      }
      states.forEach((worker, index) => {
        if (!list.children[index]) {
          list.appendChild(document.createElement('li'));
        }
        const item = list.children[index];
        item.textContent = `Worker ${String(worker.id).padStart(2, '0')}: ${worker.file || 'Aguardando arquivo'}`;
        item.title = worker.origin || '';
      });
      panel.classList.remove('hidden');
    }

    function notesRenderPreview(payload) {
      notesPreviewHead.innerHTML = '';
      notesPreviewBody.innerHTML = '';
      notesAllRows = payload.all_rows && payload.all_rows.length
        ? payload.all_rows
        : (payload.preview_rows || []);
      notesColumns = payload.columns && payload.columns.length
        ? payload.columns
        : (notesAllRows[0] ? Object.keys(notesAllRows[0]) : []);
      notesPage = 1;
      notesPageSizeValue = 25;
      notesPageSize.value = String(notesPageSizeValue);
      if (!notesColumns.length) {
        notesTableMessage.textContent = payload.message || 'Nenhuma linha disponível para visualização.';
        notesTableMessage.classList.remove('hidden');
        return;
      }
      notesTableMessage.classList.add('hidden');
      const titleRow = document.createElement('tr');
      const filterRow = document.createElement('tr');
      notesColumns.forEach((column, columnIndex) => {
        const th = document.createElement('th');
        th.textContent = column;
        titleRow.appendChild(th);
        const filterTh = document.createElement('th');
        const input = document.createElement('input');
        input.type = 'search';
        input.placeholder = 'Filtrar';
        input.setAttribute('aria-label', `Filtrar ${column}`);
        input.dataset.column = column;
        input.dataset.testid = `notes-filter-${columnIndex}`;
        input.setAttribute('data-testid', `notes-filter-${columnIndex}`);
        input.addEventListener('input', () => {
          notesPage = 1;
          notesApplyFilters();
        });
        filterTh.appendChild(input);
        filterRow.appendChild(filterTh);
      });
      notesPreviewHead.appendChild(titleRow);
      notesPreviewHead.appendChild(filterRow);
      notesApplyFilters();
    }

    function notesApplyFilters() {
      const filterInputs = Array.from(notesPreviewHead.querySelectorAll('input[data-column]'));
      notesFilteredRows = notesAllRows.filter((row) => (
        filterInputs.every((input) => {
          const query = (input.value || '').trim().toLocaleLowerCase('pt-BR');
          if (!query) {
            return true;
          }
          const value = row[input.dataset.column];
          return String(value === null || value === undefined ? '' : value)
            .toLocaleLowerCase('pt-BR')
            .includes(query);
        })
      ));

      const totalPages = Math.max(1, Math.ceil(notesFilteredRows.length / notesPageSizeValue));
      notesPage = Math.min(Math.max(1, notesPage), totalPages);
      const start = (notesPage - 1) * notesPageSizeValue;
      const pageRows = notesFilteredRows.slice(start, start + notesPageSizeValue);
      notesPreviewBody.innerHTML = '';
      pageRows.forEach((row) => {
        const tr = document.createElement('tr');
        notesColumns.forEach((column) => {
          const td = document.createElement('td');
          const value = row[column];
          td.textContent = value === null || value === undefined ? '' : String(value);
          tr.appendChild(td);
        });
        notesPreviewBody.appendChild(tr);
      });

      if (!notesFilteredRows.length) {
        notesTableMessage.textContent = 'Nenhuma operação corresponde aos filtros.';
        notesTableMessage.classList.remove('hidden');
      } else {
        notesTableMessage.classList.add('hidden');
        notesTableMessage.textContent = '';
      }
      notesPageInfo.textContent = `Página ${notesPage} de ${totalPages}`;
      notesPageFirst.disabled = notesPage <= 1;
      notesPagePrev.disabled = notesPage <= 1;
      notesPageNext.disabled = notesPage >= totalPages;
      notesPageLast.disabled = notesPage >= totalPages;
    }

    function notesBuildTsv(rows) {
      if (!rows.length) {
        return '';
      }
      const escapeCell = (value) => {
        const text = value === null || value === undefined ? '' : String(value);
        return /[\\t\\r\\n"]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
      };
      const lines = [notesColumns.map(escapeCell).join('\\t')];
      rows.forEach((row) => {
        lines.push(notesColumns.map((column) => escapeCell(row[column])).join('\\t'));
      });
      return lines.join('\\n');
    }

    async function notesCopyRows(rows, emptyTitle, emptyMessage) {
      if (!rows.length) {
        notesCopyMessage.textContent = emptyMessage;
        notesCopyMessage.classList.remove('hidden');
        notesSetStatus(emptyTitle, emptyMessage, 'Atenção');
        return;
      }
      const text = notesBuildTsv(rows);
      try {
        await navigator.clipboard.writeText(text);
        notesCopyMessage.textContent = 'Dados copiados no formato tabulado para colar no Google Sheets.';
        notesCopyMessage.classList.remove('hidden');
        notesSetStatus('Copiado', 'Dados copiados no formato tabulado para colar no Google Sheets.', 'Pronto');
      } catch (error) {
        const message = 'Não foi possível copiar automaticamente. Verifique a permissão da área de transferência ou baixe a planilha.';
        notesCopyMessage.textContent = message;
        notesCopyMessage.classList.remove('hidden');
        notesSetStatus('Erro', message, 'Falha');
      }
    }

    function notesClearResults() {
      notesVisibleResult = null;
      notesPreviousLabel.classList.add('hidden');
      notesPreviousLabel.textContent = '';
      notesPreviewHead.innerHTML = '';
      notesPreviewBody.innerHTML = '';
      notesTableMessage.classList.add('hidden');
      notesCopyMessage.classList.add('hidden');
      notesCopyMessage.textContent = '';
      notesResults.classList.add('hidden');
      notesDownload.classList.add('hidden');
      notesDownload.removeAttribute('href');
      notesAllRows = [];
      notesColumns = [];
      notesFilteredRows = [];
      notesPage = 1;
      notesPageSizeValue = 25;
      notesPageSize.value = '25';
      notesPageInfo.textContent = 'Página 1 de 1';
      document.getElementById('notes-metric-records').textContent = '0';
      document.getElementById('notes-metric-files').textContent = '0';
      document.getElementById('notes-metric-file').textContent = '-';
    }

    function notesShowResult(result, scroll = true) {
      const payload = result || {};
      notesVisibleResult = payload;
      notesResults.classList.remove('hidden');
      document.getElementById('notes-metric-records').textContent = String(payload.records_extracted || 0);
      document.getElementById('notes-metric-files').textContent = String(payload.files_received || 0);
      document.getElementById('notes-metric-format').textContent = String(payload.export_format || 'xlsx').toUpperCase();
      document.getElementById('notes-metric-file').textContent = payload.filename || '-';
      if (payload.download_url) {
        notesDownload.href = payload.download_url;
        notesDownload.setAttribute('download', payload.filename || 'notas.xlsx');
        notesDownload.classList.remove('hidden');
      }
      notesRenderPreview(payload);
      if (scroll) {
        notesResults.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }

    // Um processamento por vez: as duas abas refletem o mesmo job.
    const ACTIVE_STATUSES = ['queued', 'running', 'cancelling'];
    const STOPPING_TEXT = 'Aguarde. Terminando o arquivo em leitura...';
    const OTHER_TAB_TEXT = 'Há um processamento em andamento na outra aba.';
    const views = {
      notes: {
        setStatus: notesSetStatus,
        statusMessage: notesStatusMessage,
        queueState: notesQueueState,
        processButton: notesProcessButton,
        clearButton: notesClearButton,
        stopButton: notesStopButton,
        announcer: notesStopAnnouncer,
        rebootButton: notesRebootButton,
        shutdownButton: notesShutdownButton,
      },
      image: {
        setStatus,
        statusMessage,
        queueState,
        processButton,
        clearButton,
        stopButton: imageStopButton,
        announcer: imageStopAnnouncer,
        rebootButton,
        shutdownButton,
      },
    };
    let activeJob = null; // { id, kind }
    let startingJob = false;
    // idle, stopping, too-late (já na gravação final) ou error (o pedido falhou)
    let stopState = 'idle';
    let stopRequested = false;
    let stopOpener = null;
    let systemAction = null; // 'reboot' ou 'shutdown', do pedido até o fim
    let systemOpener = null;
    // Aviso de que o servidor desistiu da ação; vale até o próximo processamento ou ação.
    let systemFailure = null;
    let pendingChoice = null; // ação que espera a resposta do diálogo
    let serverClosed = false;

    function pause(milliseconds) {
      return new Promise((resolve) => setTimeout(resolve, milliseconds));
    }

    function refreshControls() {
      const waiting = Boolean(systemAction) || serverClosed;
      const busy = Boolean(activeJob) || startingJob || waiting;
      const stopping = stopState === 'stopping';
      Object.values(views).forEach((view) => {
        view.processButton.disabled = busy;
        view.clearButton.disabled = busy;
        view.stopButton.classList.toggle('hidden', !activeJob);
        view.stopButton.textContent = stopping ? 'Interrompendo...' : 'Interromper processamento';
        view.stopButton.disabled = stopping || waiting || stopState === 'too-late';
        view.rebootButton.disabled = stopping || waiting;
        view.shutdownButton.disabled = stopping || waiting;
      });
      const readingImage = Boolean(activeJob) && activeJob.kind === 'image';
      fileInput.disabled = readingImage;
      copyButton.disabled = readingImage;
      scrollButton.disabled = readingImage;
    }

    // Só o anúncio da aba visível é lido; a outra está oculta.
    function announce(text) {
      Object.values(views).forEach((view) => {
        if (view.announcer.textContent !== text) {
          view.announcer.textContent = text;
        }
      });
    }

    function setStatusEverywhere(title, message, state) {
      Object.values(views).forEach((view) => view.setStatus(title, message, state));
    }

    function beginJob(kind, jobId) {
      activeJob = { id: jobId, kind };
      stopState = 'idle';
      stopRequested = false;
      systemFailure = null;
      announce('');
      const other = views[kind === 'notes' ? 'image' : 'notes'];
      other.saved = { message: other.statusMessage.textContent, queue: other.queueState.textContent };
      other.statusMessage.textContent = OTHER_TAB_TEXT;
      other.queueState.textContent = 'Em andamento';
      refreshControls();
    }

    function endJob() {
      if (notesStopDialog.open) {
        notesStopDialog.close();
      }
      const other = views[activeJob.kind === 'notes' ? 'image' : 'notes'];
      if (other.saved && !systemAction && !serverClosed) {
        other.statusMessage.textContent = other.saved.message;
        other.queueState.textContent = other.saved.queue;
      }
      other.saved = null;
      activeJob = null;
      stopState = 'idle';
      refreshControls();
    }

    function showStopping() {
      stopState = 'stopping';
      refreshControls();
      // O aviso de que o servidor desistiu da ação não é sobrescrito.
      if (!systemAction && !systemFailure && activeJob) {
        views[activeJob.kind].setStatus('Interrompendo', STOPPING_TEXT, 'Interrompendo');
        announce(`Interrompendo. ${STOPPING_TEXT}`);
      }
    }

    async function requestStop() {
      if (!activeJob) {
        return;
      }
      const { id: jobId, kind } = activeJob;
      stopRequested = true;
      showStopping();
      try {
        const response = await fetch(`/api/process/cancel/${jobId}`, { method: 'POST' });
        const payload = await response.json();
        if (!response.ok) {
          throw new Error(payload.detail || `HTTP ${response.status}`);
        }
        if (!activeJob || activeJob.id !== jobId || payload.accepted) {
          return;
        }
        stopState = 'too-late';
        refreshControls();
        views[kind].setStatus('Processando', 'O processamento já está terminando...', 'Em andamento');
        announce('O processamento já está terminando.');
      } catch (error) {
        console.error('Falha ao interromper o processamento', error);
        if (!activeJob || activeJob.id !== jobId) {
          return;
        }
        const message = 'Não foi possível interromper. O processamento continua.';
        stopRequested = false;
        stopState = 'error';
        refreshControls();
        views[kind].setStatus('Erro', message, 'Falha');
        announce(message);
      }
    }

    async function pollJob(jobId, recovered) {
      let contactLost = false;
      let firstAnswer = true;
      while (activeJob && activeJob.id === jobId) {
        const kind = activeJob.kind;
        let response;
        let payload;
        try {
          response = await fetch(`/api/process/status/${jobId}`);
          if (response.status === 404) {
            return { status: 'lost' };
          }
          payload = await response.json();
          if (!response.ok) {
            throw new Error(payload.detail || `HTTP ${response.status}`);
          }
        } catch (error) {
          if (serverClosed) {
            return { status: 'closed' };
          }
          console.error('Falha ao consultar o progresso', error);
          contactLost = true;
          if (!systemAction) {
            const message = 'Sem contato com a aplicação. Tentando de novo...';
            views[kind].setStatus('Sem contato', message, 'Sem contato');
            announce(message);
          }
          await pause(700);
          continue;
        }
        const backInContact = contactLost;
        contactLost = false;
        if (kind === 'notes') {
          // Depois de recarregar, o relógio continua de onde o processamento está.
          if (recovered && firstAnswer && payload.elapsed_seconds) {
            notesProcessingStartMs = Date.now() - payload.elapsed_seconds * 1000;
          }
          notesUpdateProgress(payload.processed_files, payload.total_files);
          notesRenderWorkers(payload);
        }
        firstAnswer = false;
        if (!ACTIVE_STATUSES.includes(payload.status)) {
          return payload;
        }
        if (payload.status === 'cancelling' || (backInContact && stopState === 'stopping')) {
          showStopping();
        } else if (!systemAction && stopState !== 'stopping' && (stopState !== 'error' || backInContact)) {
          const message = kind === 'image' ? 'Lendo imagem...' : payload.message;
          if (message) {
            views[kind].setStatus('Processando', message, 'Em andamento');
          }
        }
        await pause(700);
      }
      throw new Error('A consulta do processamento foi encerrada.');
    }

    function visibleResult(kind) {
      return kind === 'image' ? imageVisibleResult : notesVisibleResult;
    }

    function startJobView(kind, total) {
      (kind === 'image' ? imagePreviousLabel : notesPreviousLabel).classList.add('hidden');
      if (kind === 'image') {
        resetProgress();
        processingStartMs = Date.now();
        setStatus('Processando', 'Lendo imagem...', 'Em andamento');
        return;
      }
      notesProcessingStartMs = Date.now();
      notesProgressSnapshot = { processed: 0, total: 0 };
      notesStartTimer();
      notesSetStatus('Processando', 'Iniciando a leitura das notas...', 'Em andamento');
      notesUpdateProgress(0, total || 1);
    }

    function finishJobView(kind) {
      if (kind !== 'notes') {
        return;
      }
      notesUpdateTime();
      notesStopTimer();
      if (!systemAction && !serverClosed) {
        loadInputSummary();
      }
    }

    function hideJobProgress(kind) {
      if (kind === 'image') {
        resetProgress();
      } else {
        notesProgressWrap.classList.add('hidden');
      }
    }

    function showJobFailure(kind, message) {
      const tableArea = kind === 'image' ? tableMessage : notesTableMessage;
      const resultArea = kind === 'image' ? results : notesResults;
      if (kind === 'image') {
        resetProgress();
      }
      views[kind].setStatus('Erro', message, 'Falha');
      announce(message);
      tableArea.textContent = message;
      tableArea.classList.remove('hidden');
      resultArea.classList.remove('hidden');
    }

    function showInterrupted(kind, status, previous) {
      const message = status.message || 'Processamento interrompido. Parciais descartados.';
      hideJobProgress(kind);
      views[kind].setStatus('Interrompido', message, 'Interrompido');
      announce(`Interrompido. ${message}`);
      // Sem "previous" a página foi recuperada: não há tabela anterior a mostrar.
      if (previous === undefined) {
        return;
      }
      // A tabela que continua na tela não é desenhada de novo: os filtros dela ficam.
      if (previous && previous !== visibleResult(kind)) {
        if (kind === 'image') {
          imageShowResult(previous);
        } else {
          notesShowResult(previous, false);
        }
      }
      const label = kind === 'image' ? imagePreviousLabel : notesPreviousLabel;
      label.textContent = previous
        ? 'Resultado anterior ao processamento interrompido'
        : 'Não há resultado anterior.';
      label.classList.remove('hidden');
    }

    function showCompleted(kind, status) {
      const result = status.result || {};
      let message = result.message || status.message || 'Processamento concluído.';
      if (kind === 'image') {
        clearPreview();
        updateProgress(1, 1);
        imageShowResult(result);
        if (result.records_extracted === 0) {
          message = 'Nenhum lançamento encontrado na imagem.';
        }
      } else {
        notesUpdateProgress(status.total_files, status.total_files);
        notesClearResults();
        notesShowResult(status.result);
      }
      if (stopRequested) {
        message = 'O processamento terminou antes de ser interrompido.';
      }
      views[kind].setStatus('Concluído', message, 'Finalizado');
      announce(message);
    }

    function showJobEnd(kind, status, previous) {
      if (status.status === 'lost') {
        const message = 'A aplicação foi reiniciada e este processamento não existe mais';
        hideJobProgress(kind);
        views[kind].setStatus('Erro', message, 'Falha');
        announce(message);
      } else if (status.status === 'failed') {
        const reason = status.error || status.message || 'Falha durante o processamento.';
        showJobFailure(
          kind,
          kind === 'image' ? `Não foi possível ler a imagem: ${reason.replace(/[.]+$/, '')}.` : reason
        );
      } else if (status.status === 'cancelled') {
        showInterrupted(kind, status, previous);
      } else {
        showCompleted(kind, status);
      }
    }

    async function followJob(kind, jobId, { total = 1, previous, recovered = false } = {}) {
      beginJob(kind, jobId);
      startJobView(kind, total);
      try {
        const status = await pollJob(jobId, recovered);
        if (status.status !== 'closed') {
          showJobEnd(kind, status, previous);
        }
      } catch (error) {
        showJobFailure(kind, error.message);
      } finally {
        endJob();
        finishJobView(kind);
        // O fim do job, visto depois da falha da ação, não apaga o aviso (BR3.5, BR3.7).
        if (systemFailure) {
          setStatusEverywhere('Erro', systemFailure, 'Falha');
          announce(systemFailure);
        }
      }
    }

    async function fetchCurrent() {
      try {
        const response = await fetch('/api/process/current', { cache: 'no-store' });
        return response.ok ? await response.json() : null;
      } catch (error) {
        return null;
      }
    }

    function isActive(job) {
      return Boolean(job) && ACTIVE_STATUSES.includes(job.status);
    }

    function followCurrent(job, openTab = false) {
      if (activeJob) {
        return;
      }
      if (openTab) {
        showPanel(job.kind === 'image' ? 'dividendos' : 'notas');
      }
      // Uma tabela que já estava na tela passa a ser o resultado anterior.
      const previous = visibleResult(job.kind) || undefined;
      followJob(job.kind, job.job_id, { total: job.total_files, previous, recovered: true });
      if (job.status === 'cancelling') {
        showStopping();
      }
    }

    // Verdadeiro quando já há um processamento ou uma ação do sistema a acompanhar.
    async function adoptCurrent(openTab = false) {
      const current = await fetchCurrent();
      if (!current) {
        return false;
      }
      if (current.app_action) {
        resumeSystemAction(current);
        return true;
      }
      if (isActive(current.job)) {
        followCurrent(current.job, openTab);
        return true;
      }
      return false;
    }

    function actionTitle(action) {
      return action === 'reboot' ? 'Reiniciando' : 'Encerrando';
    }

    function showSystemWait(interrupting, recovered = false) {
      const title = actionTitle(systemAction);
      if (interrupting) {
        stopState = 'stopping';
        setStatusEverywhere(
          recovered ? title : 'Interrompendo',
          STOPPING_TEXT,
          recovered ? `${title}...` : 'Interrompendo'
        );
        announce(`Interrompendo. ${STOPPING_TEXT}`);
      } else {
        const message = systemAction === 'reboot'
          ? 'Subindo uma nova instância com o código atual...'
          : 'Liberando recursos e finalizando o servidor...';
        setStatusEverywhere(title, message, `${title}...`);
        announce(`${title}. ${message}`);
      }
      refreshControls();
    }

    function abandonSystemAction(message) {
      systemAction = null;
      if (!activeJob) {
        stopState = 'idle';
      }
      refreshControls();
      setStatusEverywhere('Erro', message, 'Falha');
      announce(message);
    }

    // Sem prazo até a parada: o fim só é anunciado quando o servidor para de responder.
    async function watchSystemAction(action, bootId) {
      while (true) {
        await pause(700);
        let current;
        try {
          if (action === 'reboot') {
            const probe = await fetch('/api/system/health', { cache: 'no-store' });
            const health = await probe.json();
            if (bootId && health.boot_id && health.boot_id !== bootId) {
              window.location.reload();
              return;
            }
          }
          const response = await fetch('/api/process/current', { cache: 'no-store' });
          if (!response.ok) {
            continue;
          }
          current = await response.json();
        } catch (error) {
          break;
        }
        if (current.app_action_error) {
          systemFailure = action === 'reboot'
            ? 'Não foi possível reiniciar. Veja o log.'
            : 'Não foi possível encerrar. Veja o log.';
          abandonSystemAction(systemFailure);
          return;
        }
        if (isActive(current.job)) {
          followCurrent(current.job);
        }
      }

      if (action === 'shutdown') {
        serverClosed = true;
        refreshControls();
        const message = 'Servidor finalizado. A janela será fechada.';
        setStatusEverywhere('Encerrando', message, 'Finalizado');
        announce(message);
        attemptWindowClose();
        return;
      }
      try {
        await waitForNewInstance(bootId);
      } catch (error) {
        abandonSystemAction(error.message);
      }
    }

    async function performSystemAction(action) {
      if (systemAction) {
        return;
      }
      systemAction = action;
      systemFailure = null;
      showSystemWait(false);
      try {
        const response = await fetch(`/api/system/${action}`, { method: 'POST' });
        const payload = await response.json();
        if (!response.ok) {
          throw new Error(payload.detail || payload.message
            || `Não foi possível ${action === 'reboot' ? 'reiniciar' : 'encerrar'} a aplicação.`);
        }
        if (payload.interrupting_job) {
          showSystemWait(true);
        }
        await watchSystemAction(action, payload.boot_id || null);
      } catch (error) {
        abandonSystemAction(error.message);
      }
    }

    // A ação foi pedida antes (outra janela, ou antes de recarregar).
    async function resumeSystemAction(current) {
      if (systemAction) {
        return;
      }
      const action = current.app_action;
      systemAction = action;
      systemFailure = null;
      refreshControls();
      let bootId = null;
      try {
        const probe = await fetch('/api/system/health', { cache: 'no-store' });
        bootId = (await probe.json()).boot_id || null;
      } catch (error) {
        console.error('Falha ao consultar a instância atual', error);
      }
      const interrupting = isActive(current.job);
      if (interrupting) {
        followCurrent(current.job, true);
      }
      showSystemWait(interrupting, true);
      await watchSystemAction(action, bootId);
    }

    async function askSystemAction(action, opener) {
      if (systemAction) {
        return;
      }
      const current = await fetchCurrent();
      if (current && current.app_action) {
        resumeSystemAction(current);
        return;
      }
      if (current && isActive(current.job)) {
        followCurrent(current.job);
      }
      const busy = current ? isActive(current.job) : Boolean(activeJob);
      if (!busy) {
        performSystemAction(action);
        return;
      }
      pendingChoice = action;
      systemOpener = opener;
      const verb = action === 'reboot' ? 'Reiniciar' : 'Encerrar';
      systemDialogDescription.textContent =
        `${verb} a aplicação vai interrompê-lo. Os resultados parciais serão descartados.`;
      systemDialogConfirm.textContent = `Interromper e ${verb.toLowerCase()}`;
      if (!systemDialog.open) {
        systemDialog.showModal();
      }
      systemDialogContinue.focus();
    }

    async function loadInputSummary() {
      try {
        const response = await fetch('/api/process/input');
        const payload = await response.json();
        if (!response.ok) {
          notesInputSummary.textContent = payload.detail || 'Pasta de entrada indisponível.';
          return;
        }
        notesInputSummary.textContent = `${payload.total_files} PDF(s) em ${payload.folder}`;
      } catch (error) {
        notesInputSummary.textContent = 'Não foi possível ler a pasta de entrada.';
      }
    }

    document.querySelectorAll('input[name="notes-source"]').forEach((input) => {
      input.addEventListener('change', refreshNotesMode);
    });
    notesFiles.addEventListener('change', refreshNotesFileCount);

    ['dragenter', 'dragover'].forEach((eventName) => {
      notesDropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        notesDropzone.classList.add('dragover');
      });
    });
    ['dragleave', 'drop'].forEach((eventName) => {
      notesDropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        notesDropzone.classList.remove('dragover');
      });
    });
    notesDropzone.addEventListener('drop', (event) => {
      const dropped = Array.from(event.dataTransfer.files || []).filter((file) => {
        const name = (file.name || '').toLowerCase();
        return name.endsWith('.pdf') || name.endsWith('.zip');
      });
      if (!dropped.length) {
        notesSetStatus('Arquivo inválido', 'Envie apenas PDF ou ZIP.', 'Atenção');
        return;
      }
      const dataTransfer = new DataTransfer();
      dropped.forEach((file) => dataTransfer.items.add(file));
      notesFiles.files = dataTransfer.files;
      document.querySelector('input[name="notes-source"][value="upload"]').checked = true;
      refreshNotesMode();
      refreshNotesFileCount();
    });

    notesClearButton.addEventListener('click', () => {
      notesFiles.value = '';
      refreshNotesFileCount();
      notesClearResults();
      notesProgressWrap.classList.add('hidden');
      notesSetStatus('Aguardando notas', 'Escolha a pasta de entrada ou envie arquivos para processar.', 'Pronto');
    });

    notesCopyButton.addEventListener('click', async () => {
      await notesCopyRows(
        notesFilteredRows,
        'Sem dados filtrados',
        'Não há operações filtradas para copiar.'
      );
    });

    notesCopyAllButton.addEventListener('click', async () => {
      await notesCopyRows(
        notesAllRows,
        'Sem dados',
        'Não há operações para copiar.'
      );
    });

    notesPageSize.addEventListener('change', () => {
      const nextSize = Number(notesPageSize.value);
      if (!Number.isInteger(nextSize) || nextSize < 1 || nextSize > 1000) {
        notesPageSize.value = String(notesPageSizeValue);
        notesSetStatus('Tamanho inválido', 'Informe um número inteiro entre 1 e 1000.', 'Atenção');
        return;
      }
      notesPageSizeValue = nextSize;
      notesPage = 1;
      notesApplyFilters();
    });

    notesPageFirst.addEventListener('click', () => {
      notesPage = 1;
      notesApplyFilters();
    });
    notesPagePrev.addEventListener('click', () => {
      notesPage -= 1;
      notesApplyFilters();
    });
    notesPageNext.addEventListener('click', () => {
      notesPage += 1;
      notesApplyFilters();
    });
    notesPageLast.addEventListener('click', () => {
      const totalPages = Math.max(1, Math.ceil(notesFilteredRows.length / notesPageSizeValue));
      notesPage = totalPages;
      notesApplyFilters();
    });

    [rebootButton, notesRebootButton].forEach((button) => {
      button.addEventListener('click', () => askSystemAction('reboot', button));
    });
    [shutdownButton, notesShutdownButton].forEach((button) => {
      button.addEventListener('click', () => askSystemAction('shutdown', button));
    });
    systemDialogContinue.addEventListener('click', () => {
      systemDialog.close();
      systemOpener.focus();
    });
    systemDialog.addEventListener('cancel', () => {
      setTimeout(() => systemOpener.focus(), 0);
    });
    systemDialogConfirm.addEventListener('click', () => {
      systemDialog.close();
      performSystemAction(pendingChoice);
    });

    [notesStopButton, imageStopButton].forEach((button) => {
      button.addEventListener('click', () => {
        const reading = activeJob && activeJob.kind === 'image'
          ? 'A leitura da imagem termina antes de o resultado ser descartado.'
          : 'O arquivo em leitura termina antes de parar.';
        notesStopDescription.textContent = `Os resultados parciais serão descartados. ${reading}`;
        stopOpener = button;
        notesStopDialog.showModal();
        notesStopContinue.focus();
      });
    });
    notesStopContinue.addEventListener('click', () => {
      notesStopDialog.close();
      stopOpener.focus();
    });
    notesStopDialog.addEventListener('cancel', () => {
      // Esc equivale a continuar processando.
      setTimeout(() => stopOpener.focus(), 0);
    });
    notesStopConfirm.addEventListener('click', () => {
      notesStopDialog.close();
      requestStop();
    });

    notesForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      const source = notesSource();
      if (source === 'upload' && (!notesFiles.files || !notesFiles.files.length)) {
        notesSetStatus('Seleção vazia', 'Adicione ao menos um PDF ou ZIP, ou use a pasta de entrada.', 'Atenção');
        return;
      }

      if (activeJob || startingJob || systemAction) {
        return;
      }

      const formData = new FormData();
      formData.append('output_format', 'xlsx');
      formData.append('sort_by', document.getElementById('notes-sort').value || 'name');
      formData.append('orchestration', document.getElementById('notes-orchestration').checked ? 'true' : 'false');
      const year = document.getElementById('notes-year').value.trim();
      const ticker = document.getElementById('notes-ticker').value.trim();
      if (year) {
        formData.append('year', year);
      }
      if (ticker) {
        formData.append('ticker', ticker);
      }
      if (source === 'upload') {
        Array.from(notesFiles.files).forEach((file) => formData.append('files', file));
      }

      startingJob = true;
      refreshControls();
      try {
        // Outra janela pode ter começado um processamento (BR2.3).
        if (await adoptCurrent()) {
          return;
        }
        const endpoint = source === 'upload' ? '/api/process/start' : '/api/process/input/start';
        const response = await fetch(endpoint, { method: 'POST', body: formData });
        const started = await response.json();
        if (!response.ok) {
          if (response.status === 409 && await adoptCurrent()) {
            return;
          }
          throw new Error(started.detail || started.message || 'Não foi possível iniciar o processamento.');
        }
        const previous = notesVisibleResult;
        notesClearResults();
        startingJob = false;
        await followJob('notes', started.job_id, { total: started.total_files, previous });
      } catch (error) {
        showJobFailure('notes', error.message);
      } finally {
        startingJob = false;
        refreshControls();
      }
    });

    refreshFileCount();
    resetProgress();
    refreshNotesMode();
    loadInputSummary();
    // Ao abrir ou recarregar, volta a acompanhar o que estiver em andamento (BR4.1).
    adoptCurrent(true);
  </script>
</body>
</html>"""


_PREVIEW_ROW_LIMIT = 400


def _dataframe_to_sheets_text(df: pd.DataFrame) -> str:
    """Texto tabulado para colar no Google Sheets, com todas as linhas."""
    if df is None or df.empty:
        return ""
    safe = df.fillna("")
    columns = [str(column) for column in safe.columns]
    lines = ["\t".join(columns)]
    for record in safe.to_dict(orient="records"):
        lines.append(
            "\t".join(
                "" if record.get(column) is None else str(record.get(column, ""))
                for column in safe.columns
            )
        )
    return "\n".join(lines)


def _resolve_input_folder() -> Path:
    return Path(config.resolve_path(config.get_input_folder()))


def _is_note_filename(filename: str) -> bool:
    lower = (filename or "").lower()
    return lower.endswith(".pdf") or lower.endswith(".zip")


def _resolve_orchestration(explicit: Optional[str]) -> bool:
    return orchestration_enabled(explicit)


def _extrair_notas(
    temp_path: Path,
    year,
    sort_by,
    progress_callback,
    should_stop,
    orchestration: Optional[str],  # noqa: UP045
    job_id: str | None = None,
    begin_commit=None,
):
    if _resolve_orchestration(orchestration):
        from orchestration import analisar_pasta_orquestrada

        return analisar_pasta_orquestrada(
            str(temp_path),
            year_filter=year,
            sort_by=sort_by,
            progress_callback=progress_callback,
            should_stop=should_stop,
            job_id=job_id,
            begin_commit=begin_commit,
        )
    return analisar_pasta_ou_zip(
        str(temp_path),
        year_filter=year,
        sort_by=sort_by,
        progress_callback=progress_callback,
        should_stop=should_stop,
        begin_commit=begin_commit,
    )


def _build_processing_result(
    temp_path: Path,
    year: Optional[int],
    ticker: Optional[str],
    sort_by: str,
    output_format: Optional[str],
    files_received: int,
    e2e_demo: bool,
    progress_callback=None,
    should_stop=None,
    orchestration: Optional[str] = None,
    job_id: str | None = None,
    begin_commit=None,
    demo_hold: bool = False,
) -> dict[str, Any] | None:
    """Lê, filtra e exporta. Devolve None quando o processamento foi interrompido."""
    before = _snapshot_output_files()
    if e2e_demo:
        if progress_callback:
            progress_callback(
                {
                    "stage": "started",
                    "current_file": "e2e_sample.pdf",
                    "processed_files": 0,
                    "failed_files": 0,
                    "total_files": files_received,
                }
            )
            time.sleep(0.9)
            progress_callback(
                {
                    "stage": "processing",
                    "current_file": "e2e_sample.pdf",
                    "processed_files": 0,
                    "failed_files": 0,
                    "total_files": files_received,
                }
            )
            if demo_hold and should_stop is not None:
                _hold_demo_file(should_stop)
            time.sleep(0.9)
            progress_callback(
                {
                    "stage": "processed",
                    "current_file": "e2e_sample.pdf",
                    "processed_files": files_received,
                    "failed_files": 0,
                    "total_files": files_received,
                }
            )
            progress_callback(
                {
                    "stage": "finished",
                    "current_file": "",
                    "processed_files": files_received,
                    "failed_files": 0,
                    "total_files": files_received,
                }
            )
        df = _build_e2e_demo_dataframe()
    else:
        df = _extrair_notas(
            temp_path,
            year,
            sort_by,
            progress_callback,
            should_stop,
            orchestration,
            job_id=job_id,
            begin_commit=begin_commit,
        )

    # Ponto sem volta: daqui em diante há filtro, planilha e conclusão.
    if begin_commit is not None and not begin_commit():
        return None

    df = _filter_dataframe_by_ticker(df, ticker)

    if df.empty:
        return {
            "message": "Nenhum registro foi extraído dos arquivos enviados.",
            "records_extracted": 0,
            "files_received": files_received,
            "export_format": (output_format or config.get_output_format()).lower(),
            "preview_rows": [],
            "all_rows": [],
            "columns": [],
            "sheets_text": "",
            "preview_truncated": False,
            "filename": None,
            "download_url": None,
        }

    df_preview = ordenar_dados_por_data(df.copy())
    exported = exportar_dados(df, output_format, ticker)
    if not exported:
        raise RuntimeError("Os dados foram extraídos, mas não foi possível exportar o arquivo.")

    exported_file = _find_latest_export(before)
    preview_truncated = len(df_preview) > _PREVIEW_ROW_LIMIT
    complete_rows = df_preview.fillna("").to_dict(orient="records")
    preview_rows = complete_rows[:_PREVIEW_ROW_LIMIT]

    return {
        "message": f"Processamento concluído com {len(df_preview)} registro(s).",
        "records_extracted": len(df_preview),
        "files_received": files_received,
        "export_format": (output_format or config.get_output_format()).lower(),
        "columns": [str(column) for column in df_preview.columns],
        "preview_rows": preview_rows,
        "all_rows": complete_rows,
        "preview_truncated": preview_truncated,
        "sheets_text": _dataframe_to_sheets_text(df_preview),
        "filename": exported_file.name if exported_file else None,
        "download_url": f"/api/download/{exported_file.name}" if exported_file else None,
    }


def _run_processing_job(
    job_id: str,
    temp_path: Path,
    year: Optional[int],
    ticker: Optional[str],
    sort_by: str,
    output_format: Optional[str],
    files_received: int,
    e2e_demo: bool,
    remove_source: bool = True,
    orchestration: Optional[str] = None,
    demo_hold: bool = False,
) -> Exception | None:
    """Executa um job de notas. Devolve a exceção quando ele termina em falha."""

    def on_progress(progress: Dict[str, Any]) -> None:  # noqa: UP006
        total_files = int(progress.get("total_files") or 0)
        processed_files = int(progress.get("processed_files") or 0)
        current_file = str(progress.get("current_file") or "")
        stage = str(progress.get("stage") or "processing")
        if stage == "processing" and current_file:
            message = f"Processando arquivo: {current_file}"
        elif stage == "processed":
            message = f"Arquivo concluído: {current_file}"
        elif stage == "error":
            message = f"Arquivo com erro: {current_file}"
        else:
            message = "Processando arquivos..."

        _JOB_MANAGER.update_progress(
            job_id,
            total_files=total_files,
            processed_files=processed_files,
            current_file=current_file,
            message=message,
            workers=int(progress.get("workers") or 0),
            active_files=list(progress.get("active_files") or []),
            worker_states=list(progress.get("worker_states") or []),
        )

    def read() -> dict[str, Any] | None:
        return _build_processing_result(
            temp_path=temp_path,
            year=year,
            ticker=ticker,
            sort_by=sort_by,
            output_format=output_format,
            files_received=files_received,
            e2e_demo=e2e_demo,
            progress_callback=on_progress,
            should_stop=lambda: _JOB_MANAGER.stop_requested(job_id),
            orchestration=orchestration,
            job_id=job_id,
            begin_commit=lambda: _JOB_MANAGER.begin_commit(job_id),
            demo_hold=demo_hold,
        )

    try:
        return _execute_job(job_id, read, temp_path if remove_source else None)
    finally:
        if remove_source:
            shutil.rmtree(temp_path, ignore_errors=True)


def _run_image_job(
    job_id: str,
    image_bytes: bytes,
    payment_date: Optional[str],  # noqa: UP045
    e2e_demo: bool,
    demo_hold: bool = False,
) -> Exception | None:
    """Executa um job de imagem. A leitura não para no meio: o resultado é descartado."""

    def read() -> dict[str, Any]:
        _JOB_MANAGER.update_progress(job_id, message="Lendo imagem...")
        if not e2e_demo:
            return _process_image_content(image_bytes, payment_date)
        if demo_hold:
            _hold_demo_file(lambda: _JOB_MANAGER.stop_requested(job_id))
            time.sleep(0.9)
        return _build_e2e_demo_image_payload()

    return _execute_job(job_id, read, None)


def _failure_reason(exc: Exception) -> str:
    """Motivo legível de uma falha, sem o invólucro HTTP."""
    if isinstance(exc, HTTPException):
        return str(exc.__cause__ or exc.detail)
    return str(exc)


def _execute_job(
    job_id: str,
    read: Callable[[], Optional[dict[str, Any]]],  # noqa: UP045
    upload_path: Path | None,
) -> Exception | None:
    """Leva o job a um status final em todos os caminhos (BR2.2, BR3.5).

    read devolve None quando a leitura foi interrompida.
    """
    try:
        result = None
        # Um job interrompido ainda na fila não inicia a leitura.
        if _JOB_MANAGER.mark_running(job_id):
            result = read()

        # Ponto sem volta: falso quando a parada foi pedida, e o resultado é descartado.
        if result is None or not _JOB_MANAGER.begin_commit(job_id):
            _stop_job(job_id, upload_path)
            return None

        finished = _JOB_MANAGER.get(job_id) or {}
        total_files = int(finished.get("total_files") or 0)
        _JOB_MANAGER.update_progress(job_id, processed_files=total_files, total_files=total_files)
        _JOB_MANAGER.finish(
            job_id,
            "completed",
            result=result,
            message=result.get("message") or "Processamento concluído.",
        )
        return None
    except Exception as exc:
        logger.error("Falha no processamento %s: %s", job_id, exc)
        # Passar pelo ponto sem volta aqui decide, sob o lock, entre falha e parada.
        if not _JOB_MANAGER.begin_commit(job_id):
            _stop_job(job_id, upload_path)
            return None
        _JOB_MANAGER.finish(
            job_id, "failed", error=_failure_reason(exc), message="Falha durante o processamento."
        )
        return exc
    finally:
        _ensure_final_status(job_id)


def _stop_job(job_id: str, upload_path: Path | None) -> None:
    """Encerra a parada; um erro inesperado nela leva o job a failed."""
    try:
        _finish_interrupted(job_id, upload_path)
    except Exception as exc:
        logger.exception("Erro ao encerrar a parada do job %s.", job_id)
        _JOB_MANAGER.fail_stop(job_id, str(exc))


def _ensure_final_status(job_id: str) -> None:
    """Nenhum job fica ativo depois que quem o executava saiu."""
    reason = "O processamento terminou sem status final."
    if not _JOB_MANAGER.fail_stop(job_id, reason):
        # Sem efeito quando o job já está num status final.
        _JOB_MANAGER.finish(
            job_id, "failed", error=reason, message="Falha durante o processamento."
        )


def _job_partials_folder(job_id: str) -> Path:
    from orchestration import _jobs_root

    return Path(_jobs_root()) / job_id


def _finish_interrupted(job_id: str, upload_path: Path | None) -> None:
    """Apaga o que o job criou e só então o marca como interrompido.

    upload_path é a pasta temporária do envio; a pasta de entrada nunca vem aqui.
    """
    folders = [upload_path] if upload_path else []
    leftovers: list[str] = []
    try:
        folders.append(_job_partials_folder(job_id))
    except OSError as exc:
        logger.error("Não foi possível localizar os parciais do job %s: %s", job_id, exc)
        leftovers.append(f"parciais do job {job_id}")
    leftovers.extend(discard_folders(folders))
    message = None
    if leftovers:
        message = f"Interrompido. Não foi possível apagar: {', '.join(leftovers)}"
    logger.warning("Processamento %s interrompido. %s", job_id, message or "")
    _JOB_MANAGER.finish(job_id, "cancelled", message=message)


def _hold_demo_file(should_stop) -> None:
    """Segura o processamento de demonstração até o pedido de parada ou o prazo."""
    deadline = time.monotonic() + _DEMO_HOLD_SECONDS
    while not should_stop() and time.monotonic() < deadline:
        time.sleep(0.05)


def _safe_output_path(filename: str) -> Path:
    candidate = (OUTPUT_DIR / filename).resolve()
    if OUTPUT_DIR.resolve() not in candidate.parents and candidate != OUTPUT_DIR.resolve():
        raise HTTPException(status_code=400, detail="Nome de arquivo inválido.")
    return candidate


def _snapshot_output_files() -> set[str]:
    return {path.name for path in OUTPUT_DIR.glob("dados_extraidos*")}


def _find_latest_export(before: set[str]) -> Optional[Path]:
    candidates = [path for path in OUTPUT_DIR.glob("dados_extraidos*") if path.name not in before]
    if not candidates:
        candidates = list(OUTPUT_DIR.glob("dados_extraidos*"))
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def _should_use_e2e_demo(files: List[UploadFile]) -> bool:
    """Habilita dados fixos apenas em execução E2E quando explicitamente solicitado."""
    if os.getenv("WEBAPP_E2E_DEMO") != "1":
        return False
    demo_names = {"e2e_sample.pdf", _DEMO_HOLD_FILE}
    return any((upload.filename or "").lower() in demo_names for upload in files)


def _build_e2e_demo_dataframe() -> pd.DataFrame:
    """Gera dados determinísticos para screenshots E2E com preview e download."""
    return pd.DataFrame(
        {
            "Data": ["10/05/2026", "11/05/2026", "12/05/2026", "13/05/2026"],
            "Ticker": ["VALE3", "PETR4", "PSSA3", "ITSA4"],
            "Operação": ["C", "V", "C", "C"],
            "Quantidade": [10, 5, 30, 12],
            "Preço": ["58.42", "37.10", "28.33", "11.90"],
        }
    )


async def _persist_uploads(files: List[UploadFile], destination: Path) -> None:
    for upload in files:
        file_name = os.path.basename(upload.filename or "arquivo_enviado")
        target = destination / file_name
        content = await upload.read()
        target.write_bytes(content)


def _server_started_label() -> str:
    return SERVER_STARTED_AT.strftime("%d/%m/%Y %H:%M:%S")


def _render_page() -> str:
    checked = "checked" if orchestration_enabled() else ""
    return HTML_PAGE.replace("__SERVER_STARTED_AT__", _server_started_label()).replace(
        "__ORCHESTRATION_CHECKED__", checked
    )


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(_render_page())


async def _read_image_upload(file: UploadFile, demo: bool) -> bytes:
    """Valida o envio antes de criar o job: recusa com 400 o que não é imagem."""
    content_type = (file.content_type or "").lower()
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Envie um arquivo de imagem.")

    image_bytes = await file.read()
    if not demo:
        try:
            with Image.open(BytesIO(image_bytes)) as image:
                image.verify()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Imagem inválida: {exc}") from exc
    return image_bytes


def _is_demo_hold_image(file: UploadFile) -> bool:
    return Path(file.filename or "").stem.lower() == _DEMO_HOLD_IMAGE_STEM


def _sync_response(job_id: str, failure: Exception | None) -> JSONResponse:
    """Resposta das rotas antigas, que respondem no fim do processamento."""
    job = _JOB_MANAGER.get(job_id) or {}
    if job.get("status") == "completed":
        return JSONResponse(content=job.get("result"))
    if job.get("status") == "cancelled":
        return JSONResponse(content={"job_id": job_id, "status": "cancelled"})
    if isinstance(failure, HTTPException):
        raise failure
    detail = str(failure) if failure else job.get("error") or "Falha durante o processamento."
    raise HTTPException(status_code=500, detail=detail) from failure


@app.post("/api/process-image")
async def process_image(
    file: UploadFile = File(...),
    payment_date: Optional[str] = Form(default=None),
):
    demo = os.getenv("WEBAPP_E2E_DEMO") == "1"
    image_bytes = await _read_image_upload(file, demo)

    try:
        job_id = _JOB_MANAGER.start("image", 1, "Lendo imagem...")
    except JobBusyError as exc:
        return _busy_response(exc)

    failure = await run_in_threadpool(
        _run_image_job,
        job_id,
        image_bytes,
        payment_date,
        demo,
        demo and _is_demo_hold_image(file),
    )
    return _sync_response(job_id, failure)


@app.post("/api/process-image/start")
async def start_image_job(
    file: UploadFile = File(...),  # noqa: B008
    payment_date: Optional[str] = Form(default=None),  # noqa: UP045
):
    demo = os.getenv("WEBAPP_E2E_DEMO") == "1"
    image_bytes = await _read_image_upload(file, demo)

    try:
        job_id = _JOB_MANAGER.start("image", 1, "Lendo imagem...")
    except JobBusyError as exc:
        return _busy_response(exc)

    try:
        threading.Thread(
            target=_run_image_job,
            args=(job_id, image_bytes, payment_date, demo, demo and _is_demo_hold_image(file)),
            daemon=True,
        ).start()
    except BaseException as exc:
        _JOB_MANAGER.finish(job_id, "failed", error=str(exc), message="Falha ao iniciar a leitura.")
        raise

    return JSONResponse(content={"job_id": job_id, "total_files": 1})


@app.post("/api/process")
async def process_files(
    files: List[UploadFile] = File(...),
    year: Optional[int] = Form(default=None),
    ticker: Optional[str] = Form(default=None),
    sort_by: str = Form(default="name"),
    output_format: Optional[str] = Form(default=None),
    orchestration: Optional[str] = Form(default=None),
):
    if not files:
        raise HTTPException(status_code=400, detail="Envie ao menos um arquivo PDF ou ZIP.")

    try:
        job_id = _JOB_MANAGER.start("notes", len(files))
    except JobBusyError as exc:
        return _busy_response(exc)

    temp_path = await _receive_uploads(job_id, files)
    failure = await run_in_threadpool(
        _run_processing_job,
        job_id,
        temp_path,
        year,
        ticker,
        sort_by,
        output_format,
        len(files),
        _should_use_e2e_demo(files),
        True,
        orchestration,
    )
    return _sync_response(job_id, failure)


async def _receive_uploads(job_id: str, files: List[UploadFile]) -> Path:  # noqa: UP006
    """Grava o envio numa pasta temporária; se falhar, o job termina em failed."""
    temp_path = None
    try:
        temp_path = Path(tempfile.mkdtemp(prefix="extrator_web_job_"))
        await _persist_uploads(files, temp_path)
    except BaseException as exc:
        # Sem isto, o job ficaria na fila e recusaria todos os próximos.
        if temp_path:
            shutil.rmtree(temp_path, ignore_errors=True)
        _JOB_MANAGER.finish(
            job_id, "failed", error=str(exc), message="Falha ao receber os arquivos."
        )
        raise
    return temp_path


def _start_worker(job_id: str, worker: threading.Thread, upload_path: Path | None) -> None:
    """Inicia a thread do job; se não der, ele termina em failed em vez de ficar na fila."""
    try:
        worker.start()
    except BaseException as exc:
        if upload_path:
            shutil.rmtree(upload_path, ignore_errors=True)
        _JOB_MANAGER.finish(job_id, "failed", error=str(exc), message="Falha ao iniciar a leitura.")
        raise


def _busy_response(exc: JobBusyError) -> JSONResponse:
    content = {"detail": str(exc)}
    if exc.job_id:
        content["job_id"] = exc.job_id
    return JSONResponse(status_code=409, content=content)


@app.post("/api/process/start")
async def start_process_job(
    files: List[UploadFile] = File(...),
    year: Optional[int] = Form(default=None),
    ticker: Optional[str] = Form(default=None),
    sort_by: str = Form(default="name"),
    output_format: Optional[str] = Form(default=None),
    orchestration: Optional[str] = Form(default=None),
):
    note_files = [upload for upload in files if _is_note_filename(upload.filename or "")]
    if not note_files:
        raise HTTPException(status_code=400, detail="Envie ao menos um arquivo PDF ou ZIP.")

    try:
        job_id = _JOB_MANAGER.start(
            "notes", len(note_files), "Fila criada. Processamento será iniciado."
        )
    except JobBusyError as exc:
        return _busy_response(exc)

    temp_path = await _receive_uploads(job_id, note_files)

    e2e_demo = _should_use_e2e_demo(note_files)
    worker = threading.Thread(
        target=_run_processing_job,
        kwargs={
            "job_id": job_id,
            "temp_path": temp_path,
            "year": year,
            "ticker": ticker,
            "sort_by": sort_by,
            "output_format": output_format,
            "files_received": len(note_files),
            "e2e_demo": e2e_demo,
            "demo_hold": e2e_demo
            and any((upload.filename or "").lower() == _DEMO_HOLD_FILE for upload in note_files),
            "remove_source": True,
            "orchestration": orchestration,
        },
        daemon=True,
    )
    _start_worker(job_id, worker, temp_path)

    return JSONResponse(content={"job_id": job_id, "total_files": len(note_files)})


@app.get("/api/process/input")
def input_folder_status():
    folder = _resolve_input_folder()
    exists = folder.is_dir()
    total = _count_total_pdfs(str(folder)) if exists else 0
    return JSONResponse(
        content={
            "folder": str(folder),
            "exists": exists,
            "total_files": total,
        }
    )


@app.post("/api/process/input/start")
async def start_input_process_job(
    year: Optional[int] = Form(default=None),
    ticker: Optional[str] = Form(default=None),
    sort_by: str = Form(default="name"),
    output_format: Optional[str] = Form(default=None),
    orchestration: Optional[str] = Form(default=None),
):
    folder = _resolve_input_folder()
    if not folder.is_dir():
        raise HTTPException(status_code=404, detail=f"Pasta de entrada não encontrada: {folder}")

    total = _count_total_pdfs(str(folder))
    if total <= 0:
        raise HTTPException(status_code=400, detail="Nenhum PDF encontrado na pasta de entrada.")

    try:
        job_id = _JOB_MANAGER.start(
            "notes", total, "Fila criada. A pasta de entrada será processada."
        )
    except JobBusyError as exc:
        return _busy_response(exc)

    worker = threading.Thread(
        target=_run_processing_job,
        kwargs={
            "job_id": job_id,
            "temp_path": folder,
            "year": year,
            "ticker": ticker,
            "sort_by": sort_by,
            "output_format": output_format,
            "files_received": total,
            "e2e_demo": False,
            "remove_source": False,
            "orchestration": orchestration,
        },
        daemon=True,
    )
    # Sem upload_path: a pasta de entrada é de quem usa e nunca é apagada.
    _start_worker(job_id, worker, None)
    return JSONResponse(content={"job_id": job_id, "total_files": total})


@app.get("/api/process/status/{job_id}")
def get_process_status(job_id: str):
    job = _JOB_MANAGER.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job não encontrado.")

    return JSONResponse(content=_job_payload(job_id, job))


@app.get("/api/process/current")
def get_current_process():
    """O processamento mais recente e a ação do sistema pendente (BR4.1)."""
    job = _JOB_MANAGER.current()
    return JSONResponse(
        content={
            "job": _job_payload(job["job_id"], job) if job else None,
            "app_action": _JOB_MANAGER.app_action,
            "app_action_error": _JOB_MANAGER.app_action_error,
        }
    )


def _job_payload(job_id: str, job: Dict[str, Any]) -> Dict[str, Any]:  # noqa: UP006
    total_files = int(job.get("total_files") or 0)
    processed_files = int(job.get("processed_files") or 0)
    progress_percent = (
        min(100, max(0, round((processed_files / total_files) * 100))) if total_files > 0 else 0
    )
    started_at = job.get("started_at")
    elapsed_seconds = round(max(0.0, time.time() - float(started_at)), 1) if started_at else 0
    eta_seconds = None
    if total_files > 0 and 0 < processed_files < total_files and elapsed_seconds > 0:
        eta_seconds = round(elapsed_seconds / processed_files * (total_files - processed_files), 1)

    return {
        "job_id": job_id,
        "kind": job.get("kind") or "notes",
        "phase": job.get("phase") or "processing",
        "status": job.get("status"),
        "message": job.get("message"),
        "current_file": job.get("current_file"),
        "workers": int(job.get("workers") or 0),
        "active_files": list(job.get("active_files") or []),
        "worker_states": list(job.get("worker_states") or []),
        "processed_files": processed_files,
        "total_files": total_files,
        "progress_percent": progress_percent,
        "elapsed_seconds": elapsed_seconds,
        "eta_seconds": eta_seconds,
        "result": job.get("result"),
        "error": job.get("error"),
    }


@app.post("/api/process/cancel/{job_id}")
def cancel_process_job(job_id: str):
    try:
        accepted = _JOB_MANAGER.request_stop(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Job não encontrado.") from exc

    job = _JOB_MANAGER.get(job_id) or {}
    return JSONResponse(
        content={
            "job_id": job_id,
            "status": job.get("status"),
            "accepted": accepted,
            "message": job.get("message"),
        }
    )


@app.get("/api/system/health")
def system_health():
    return JSONResponse(
        content={
            "status": "ok",
            "boot_id": BOOT_ID,
            "orchestration_enabled": orchestration_enabled(),
        }
    )


@app.post("/api/system/shutdown")
def shutdown_webapp():
    if not bool(getattr(app.state, "allow_shutdown", False)):
        raise HTTPException(status_code=403, detail="Encerramento remoto não está habilitado.")

    job_id = _request_system_action("shutdown")
    return JSONResponse(
        content={
            "status": "shutting_down",
            "message": "Servidor será encerrado em instantes.",
            "interrupting_job": job_id,
        }
    )


@app.post("/api/system/reboot")
def reboot_webapp():
    if not bool(getattr(app.state, "allow_shutdown", False)):
        raise HTTPException(status_code=403, detail="Reinício remoto não está habilitado.")

    job_id = _request_system_action("reboot")
    return JSONResponse(
        content={
            "status": "rebooting",
            "boot_id": BOOT_ID,
            "message": "Uma nova instância será carregada em instantes.",
            "interrupting_job": job_id,
        }
    )


def _download_media_type(filename: str) -> str:
    """Tipo do arquivo de saída, independente do registro de MIME do sistema."""
    known = {
        ".csv": "text/csv",
        ".json": "application/json",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    return (
        known.get(Path(filename).suffix.lower())
        or mimetypes.guess_type(filename)[0]
        or "application/octet-stream"
    )


@app.get("/api/download/{filename}")
def download_file(filename: str):
    file_path = _safe_output_path(filename)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")

    media_type = _download_media_type(file_path.name)
    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type=media_type,
    )


if __name__ == "__main__":
    import argparse

    import uvicorn

    parser = argparse.ArgumentParser(description="Executa o frontend web do extrator.")
    parser.add_argument("--host", default="0.0.0.0", help="Host de bind do servidor web.")
    parser.add_argument("--port", type=int, default=_DEFAULT_PORT, help="Porta do servidor web.")
    parser.set_defaults(open_browser=os.getenv("WEBAPP_E2E_DEMO") != "1")
    parser.add_argument(
        "--open-browser",
        dest="open_browser",
        action="store_true",
        help="Força abertura automática da URL do frontend no navegador.",
    )
    parser.add_argument(
        "--no-open-browser",
        dest="open_browser",
        action="store_false",
        help="Não abre a URL automaticamente no navegador.",
    )
    parser.add_argument(
        "--browser-delay",
        type=float,
        default=1.0,
        help="Atraso (segundos) antes de abrir o navegador automaticamente.",
    )
    parser.add_argument(
        "--orchestration",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Define o padrão do processamento paralelo nesta instância. A caixa da página ainda pode mudar cada job.",
    )
    args = parser.parse_args()

    if args.orchestration is not None:
        # O reinício da aplicação reutiliza o mesmo argv, então o valor se mantém.
        os.environ["EXTRATOR_ORQUESTRATION"] = "true" if args.orchestration else "false"

    app.state.allow_shutdown = True
    if args.open_browser:
        browser_host = args.host
        if browser_host in {"0.0.0.0", "::"}:
            browser_host = "127.0.0.1"
        _schedule_browser_open(f"http://{browser_host}:{args.port}", args.browser_delay)

    uvicorn.run(app, host=args.host, port=args.port, reload=False)
