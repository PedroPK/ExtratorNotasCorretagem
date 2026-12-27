"""Processamento paralelo de PDFs com reconciliação no fim.

Cada worker lê um PDF inteiro e grava um parcial. O reducer junta os
parciais pelo índice definido antes da execução e só então chama
deduplicar_operacoes_sobrepostas. Este módulo não decide a feature flag.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
import zipfile
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from feature_flags import orchestration_workers


def _extrator():
    import extratorNotasCorretagem as extrator

    return extrator


def reduzir_parciais(parciais: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Junta operações na ordem do índice e aplica a deduplicação atual."""
    ordenados = sorted(parciais, key=lambda parcial: int(parcial.get("index") or 0))
    operacoes: List[Dict[str, Any]] = []
    for parcial in ordenados:
        operacoes.extend(parcial.get("operations") or [])
    return _extrator().deduplicar_operacoes_sobrepostas(operacoes)


def _jobs_root() -> str:
    from config import get_config

    config = get_config()
    relative = config.get("orchestration.jobs.folder", "resouces/output/jobs")
    root = config.resolve_path(relative)
    os.makedirs(root, exist_ok=True)
    return root


def _origem_da_tarefa(tarefa: Dict[str, Any]) -> str:
    if tarefa.get("type") == "zip_entry":
        return f"{tarefa['zip']}::{tarefa['name']}"
    return tarefa.get("path") or tarefa.get("_name") or ""


def _gravar_parcial(job_dir: str, parcial: Dict[str, Any]) -> str:
    indice = int(parcial["index"])
    destino = os.path.join(job_dir, "parts", f"{indice:04d}.json")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    temporario = f"{destino}.{uuid.uuid4().hex}.tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(parcial, arquivo, ensure_ascii=False, indent=2)
    os.replace(temporario, destino)
    return destino


def _adquirir_lock(job_dir: str) -> bool:
    caminho = os.path.join(job_dir, "reduce.lock")
    try:
        fd = os.open(caminho, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as arquivo:
        arquivo.write(datetime.now().isoformat(timespec="seconds"))
    return True


def _processar_tarefa(tarefa: Dict[str, Any]) -> Dict[str, Any]:
    extrator = _extrator()
    metricas: List[Dict[str, Any]] = []
    try:
        if tarefa["type"] == "file":
            operacoes = extrator.processar_pdf(
                tarefa["path"],
                metrics_collector=metricas,
                origem=tarefa["path"],
            )
        else:
            with zipfile.ZipFile(tarefa["zip"], "r") as arquivo_zip:
                with arquivo_zip.open(tarefa["name"]) as entrada:
                    conteudo = extrator.criar_bytesio_com_nome(
                        entrada.read(),
                        os.path.basename(tarefa["name"]),
                    )
                    operacoes = extrator.processar_pdf(
                        conteudo,
                        metrics_collector=metricas,
                        origem=_origem_da_tarefa(tarefa),
                    )
        status = "success" if operacoes else "warning"
        erro = None
    except Exception as exc:
        operacoes = []
        metricas = [
            {
                "file_name": tarefa.get("_name") or "",
                "status": "error",
                "page_count": 0,
                "records_extracted": 0,
                "elapsed_seconds": 0.0,
                "avg_seconds_per_page": 0.0,
                "avg_seconds_per_record": 0.0,
                "pages": [],
                "error": str(exc),
            }
        ]
        status = "error"
        erro = str(exc)

    return {
        "index": tarefa["index"],
        "file_name": tarefa.get("_name") or "",
        "origin": _origem_da_tarefa(tarefa),
        "status": status,
        "error": erro,
        "operations": operacoes or [],
        "metrics": metricas[0] if metricas else None,
    }


def analisar_pasta_orquestrada(
    caminho,
    year_filter: Optional[int] = None,
    sort_by: str = "name",
    progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    should_stop: Optional[Callable[[], bool]] = None,
    stats_output_path: Optional[List[str]] = None,
    workers: Optional[int] = None,
    job_id: Optional[str] = None,
    begin_commit: Callable[[], bool] | None = None,
):
    """Lê os PDFs em paralelo e devolve o DataFrame já reconciliado.

    Com should_stop, um arquivo só é entregue quando um worker fica livre.
    Se begin_commit devolver falso, nenhuma estatística é gravada e o
    resultado é descartado.
    """
    extrator = _extrator()
    logger = extrator.logger
    inicio = datetime.now()
    execution_stats = extrator._build_execution_stats(caminho, year_filter, sort_by)
    execution_stats["execution_mode"] = "orchestrated"
    execution_stats["worker_count"] = None
    arquivos_processados = 0
    arquivos_erro = 0
    progresso_lock = threading.Lock()

    def _parar() -> bool:
        if extrator.stop_processing:
            return True
        if should_stop is None:
            return False
        try:
            return bool(should_stop())
        except Exception:
            return False

    def _interrompido() -> bool:
        if begin_commit is None or begin_commit():
            return False
        logger.warning("⏹️  Processamento interrompido: nenhuma estatística foi gravada.")
        return True

    worker_threads: Dict[threading.Thread, int] = {}
    ativos: Dict[int, Dict[str, str]] = {}
    workers_em_uso = 0

    def _notificar(current_file: str, stage: str, total: int) -> None:
        if progress_callback is None:
            return
        try:
            progress_callback(
                {
                    "stage": stage,
                    "current_file": current_file,
                    "processed_files": arquivos_processados,
                    "failed_files": arquivos_erro,
                    "total_files": total,
                    "workers": workers_em_uso,
                    "active_files": [ativos[chave]["file"] for chave in sorted(ativos)],
                    "worker_states": [
                        {
                            "id": indice,
                            "file": ativos[indice]["file"] if indice in ativos else None,
                            "origin": ativos[indice]["origin"] if indice in ativos else None,
                        }
                        for indice in range(1, workers_em_uso + 1)
                    ],
                }
            )
        except Exception:
            pass

    def _executar(tarefa: Dict[str, Any], total: int) -> Dict[str, Any]:
        nome = tarefa.get("_name") or ""
        with progresso_lock:
            thread = threading.current_thread()
            if thread not in worker_threads:
                worker_threads[thread] = len(worker_threads) + 1
            worker_id = worker_threads[thread]
            ativos[worker_id] = {"file": nome, "origin": _origem_da_tarefa(tarefa)}
            _notificar(nome, "processing", total)
        try:
            return _processar_tarefa(tarefa)
        finally:
            with progresso_lock:
                ativos.pop(worker_id, None)
                _notificar(nome, "worker_idle", total)

    try:
        logger.info("=" * 60)
        logger.info("🚀 INICIANDO PROCESSAMENTO PARALELO")
        if year_filter is not None:
            logger.info(f"🔍 Filtro de ano ativo: {year_filter}")
        logger.info("=" * 60)

        lote = extrator.montar_tarefas(caminho, year_filter=year_filter, sort_by=sort_by)
        caminho = lote["caminho"]
        execution_stats["input_path"] = caminho
        if lote["erro"] == "missing":
            logger.error(f"✗ Caminho não encontrado: {caminho}")
            return pd.DataFrame()

        execution_stats["totals"]["estimated_pdfs"] = lote["estimados"]
        logger.info(f"📥 Total estimado de PDFs para processar: {lote['estimados']}")
        if lote["erro"] == "empty":
            logger.warning("⚠️  Nenhum arquivo PDF encontrado para processar")
            return pd.DataFrame()
        if lote["erro"] == "invalid":
            logger.error(f"✗ Caminho não é arquivo ZIP ou pasta: {caminho}")
            return pd.DataFrame()

        tarefas = []
        for indice, tarefa in enumerate(lote["tarefas"]):
            numerada = dict(tarefa)
            numerada["index"] = indice
            tarefas.append(numerada)
        total = len(tarefas)
        ignorados = lote["ignorados"]
        worker_count = workers if workers is not None else orchestration_workers()
        execution_stats["worker_count"] = worker_count
        job_id = job_id or uuid.uuid4().hex
        job_dir = os.path.join(_jobs_root(), job_id)
        os.makedirs(os.path.join(job_dir, "parts"), exist_ok=True)

        logger.info(
            "🗂️  Ordenação de arquivos: %s | %d arquivo(s) a processar | %d worker(s)",
            sort_by,
            total,
            worker_count,
        )
        logger.info(f"📁 Parciais do job {job_id}: {job_dir}")

        workers_em_uso = max(1, min(worker_count, total)) if total else 0
        if tarefas:
            _notificar("", "started", total)

        parciais: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futuros = {}
            pendentes = list(tarefas)
            # Sem função de parada (linha de comando), tudo é enfileirado de uma vez.
            limite = worker_count if should_stop is not None else max(total, 1)

            def _entregar() -> None:
                while pendentes and len(futuros) < limite:
                    if _parar():
                        logger.warning(
                            "⏸️ Interrupção detectada — os arquivos ainda não iniciados não serão lidos."
                        )
                        pendentes.clear()
                        return
                    tarefa = pendentes.pop(0)
                    futuros[pool.submit(_executar, tarefa, total)] = tarefa

            _entregar()
            while futuros:
                concluidos, _ = wait(futuros, return_when=FIRST_COMPLETED)
                for futuro in concluidos:
                    tarefa = futuros.pop(futuro)
                    nome = tarefa.get("_name") or ""
                    try:
                        parcial = futuro.result()
                    except Exception as exc:
                        parcial = {
                            "index": tarefa["index"],
                            "file_name": nome,
                            "origin": _origem_da_tarefa(tarefa),
                            "status": "error",
                            "error": str(exc),
                            "operations": [],
                            "metrics": None,
                        }
                    parcial["job_id"] = job_id
                    _gravar_parcial(
                        job_dir,
                        {chave: valor for chave, valor in parcial.items() if chave != "metrics"},
                    )
                    with progresso_lock:
                        if parcial["status"] == "error":
                            arquivos_erro += 1
                            _notificar(nome, "error", total)
                        else:
                            arquivos_processados += 1
                            _notificar(nome, "processed", total)
                    parciais.append(parcial)
                    if parcial.get("metrics"):
                        execution_stats["files"].append(parcial["metrics"])
                _entregar()

        if not _adquirir_lock(job_dir):
            logger.warning(f"↩️  Reducer do job {job_id} já foi executado.")

        total_bruto = sum(len(parcial.get("operations") or []) for parcial in parciais)
        operacoes = reduzir_parciais(parciais)
        descartados = total_bruto - len(operacoes)
        tempo_total = (datetime.now() - inicio).total_seconds()

        logger.info("\n" + "=" * 60)
        logger.info("📊 RESUMO DO PROCESSAMENTO PARALELO")
        logger.info("=" * 60)
        logger.info(f"✓ Arquivos processados com sucesso: {arquivos_processados}")
        if arquivos_erro > 0:
            logger.warning(f"⚠️  Arquivos com erro: {arquivos_erro}")
        if ignorados > 0:
            logger.info(f"⏭️ Arquivos ignorados (fora do filtro de ano): {ignorados}")
        logger.info(f"📈 Total de registros extraídos: {total_bruto}")
        if descartados > 0:
            logger.info(
                f"↩️  Registros descartados por data repetida em outro arquivo: {descartados}"
            )
            logger.info(f"📈 Total de registros considerados: {len(operacoes)}")
        logger.info(f"⏱️  Tempo total de processamento: {extrator._format_elapsed(tempo_total)}")
        logger.info("=" * 60)

        execution_stats["totals"]["processed_files"] = arquivos_processados
        execution_stats["totals"]["failed_files"] = arquivos_erro
        execution_stats["totals"]["ignored_files"] = ignorados
        execution_stats["totals"]["pages_processed"] = sum(
            int(file_stat.get("page_count") or 0) for file_stat in execution_stats["files"]
        )
        execution_stats["totals"]["records_extracted"] = len(operacoes)
        execution_stats["totals"]["records_discarded_overlap"] = descartados
        if _interrompido():
            return pd.DataFrame()
        execution_stats = extrator._finalize_execution_stats(
            execution_stats,
            "cancelled" if _parar() else "completed",
        )
        stats_path = extrator._write_execution_stats(execution_stats)
        logger.info(f"🧾 Estatísticas da execução salvas em: {stats_path}")
        if stats_output_path is not None:
            stats_output_path.append(stats_path)
        if tarefas:
            _notificar("", "finished", total)
        return pd.DataFrame(operacoes)
    except Exception as exc:
        logger.error(f"✗ Erro inesperado durante o processamento paralelo: {str(exc)}")
        execution_stats["error"] = str(exc)
        if _interrompido():
            return pd.DataFrame()
        execution_stats = extrator._finalize_execution_stats(execution_stats, "failed")
        stats_path = extrator._write_execution_stats(execution_stats)
        logger.info(f"🧾 Estatísticas da execução salvas em: {stats_path}")
        if stats_output_path is not None:
            stats_output_path.append(stats_path)
        return pd.DataFrame()
