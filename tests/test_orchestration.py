"""Feature flag e reducer do processamento paralelo."""

import json
import os

import pytest

import extratorNotasCorretagem as extrator
import execution_stats
from feature_flags import orchestration_enabled, parse_flag
from orchestration import analisar_pasta_orquestrada, reduzir_parciais


def _op(data, arquivo, quantidade, origem=None):
    return {
        "Data": data,
        "Ticker": "VALE3",
        "Operação": "C",
        "Quantidade": quantidade,
        "Preço": "10.00",
        "_arquivo": arquivo,
        "_pagina": 1,
        "_origem": origem or arquivo,
    }


def test_parse_flag_aceita_os_textos_ligados_e_desligados():
    assert parse_flag("true") is True
    assert parse_flag("0") is False
    assert parse_flag("não") is False
    assert parse_flag("") is None
    assert parse_flag("talvez") is None
    assert parse_flag(True) is True


def test_flag_explicita_vence_ambiente_e_configuracao(monkeypatch):
    monkeypatch.setenv("EXTRATOR_ORQUESTRATION", "true")
    assert orchestration_enabled("false") is False
    assert orchestration_enabled("true") is True


def test_flag_de_ambiente_vence_a_configuracao(monkeypatch):
    monkeypatch.setenv("EXTRATOR_ORQUESTRATION", "on")
    monkeypatch.setitem(extrator.config.configs, "orchestration.enabled", "false")
    assert orchestration_enabled() is True

    monkeypatch.setenv("EXTRATOR_ORQUESTRATION", "off")
    monkeypatch.setitem(extrator.config.configs, "orchestration.enabled", "true")
    assert orchestration_enabled() is False


def test_flag_padrao_fica_desligada(monkeypatch):
    monkeypatch.delenv("EXTRATOR_ORQUESTRATION", raising=False)
    monkeypatch.setitem(extrator.config.configs, "orchestration.enabled", "false")
    assert orchestration_enabled() is False


def test_reducer_desempata_pelo_indice_e_nao_pela_ordem_de_chegada():
    parcial_a = {
        "index": 0,
        "operations": [_op("04/05/2021", "a.pdf", "1")],
    }
    parcial_b = {
        "index": 1,
        "operations": [_op("04/05/2021", "b.pdf", "9")],
    }

    chegada_invertida = reduzir_parciais([parcial_b, parcial_a])
    ordem_estavel = extrator.deduplicar_operacoes_sobrepostas(
        parcial_a["operations"] + parcial_b["operations"]
    )

    assert chegada_invertida == ordem_estavel
    assert chegada_invertida[0]["Quantidade"] == "1"


def test_progresso_informa_instancias_e_arquivos_ativos(tmp_path, monkeypatch):
    import threading

    pasta = tmp_path / "notas"
    pasta.mkdir()
    (pasta / "a.pdf").write_bytes(b"%PDF-1.4")
    (pasta / "b.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setitem(extrator.config.configs, "orchestration.jobs.folder", str(tmp_path / "jobs"))
    monkeypatch.setattr(extrator, "_write_execution_stats", lambda stats: str(tmp_path / "stats.json"))
    barreira = threading.Barrier(2, timeout=10)

    def fake_processar_pdf(pdf_file, senha=None, metrics_collector=None, origem=None):
        barreira.wait()
        return []

    monkeypatch.setattr(extrator, "processar_pdf", fake_processar_pdf)
    eventos = []

    analisar_pasta_orquestrada(
        str(pasta), workers=2, progress_callback=lambda evento: eventos.append(dict(evento))
    )

    assert {evento["workers"] for evento in eventos} == {2}
    simultaneos = max(len(evento["active_files"]) for evento in eventos)
    assert simultaneos == 2
    assert eventos[-1]["active_files"] == []


def test_workers_mantem_identidade_ao_processar_arquivos(tmp_path, monkeypatch):
    import threading

    pasta = tmp_path / "notas"
    pasta.mkdir()
    for nome in ("a.pdf", "b.pdf", "c.pdf"):
        (pasta / nome).write_bytes(b"%PDF-1.4")
    monkeypatch.setitem(extrator.config.configs, "orchestration.jobs.folder", str(tmp_path / "jobs"))
    monkeypatch.setattr(extrator, "_write_execution_stats", lambda stats: str(tmp_path / "stats.json"))
    ambos_iniciados = threading.Barrier(2, timeout=10)
    terceiro_iniciado = threading.Event()
    threads = {}
    eventos = []

    def fake_processar_pdf(pdf_file, senha=None, metrics_collector=None, origem=None):
        nome = os.path.basename(pdf_file)
        threads[nome] = threading.current_thread()
        if nome in ("a.pdf", "b.pdf"):
            ambos_iniciados.wait()
        if nome == "a.pdf":
            assert terceiro_iniciado.wait(10)
        if nome == "c.pdf":
            terceiro_iniciado.set()
        return []

    monkeypatch.setattr(extrator, "processar_pdf", fake_processar_pdf)
    analisar_pasta_orquestrada(str(pasta), workers=2, progress_callback=eventos.append)

    assert threads["a.pdf"] != threads["b.pdf"]
    assert threads["b.pdf"] == threads["c.pdf"]
    iniciado = [evento for evento in eventos if evento["stage"] == "processing"]
    ids = {
        evento["current_file"]: next(
            worker["id"] for worker in evento["worker_states"]
            if worker["file"] == evento["current_file"]
        )
        for evento in iniciado
    }
    assert ids["a.pdf"] != ids["b.pdf"]
    assert ids["b.pdf"] == ids["c.pdf"]
    evento_c = next(evento for evento in iniciado if evento["current_file"] == "c.pdf")
    assert {worker["file"] for worker in evento_c["worker_states"]} == {"a.pdf", "c.pdf"}
    assert all(worker["file"] is None for worker in eventos[-1]["worker_states"])
    assert all([worker["id"] for worker in evento["worker_states"]] == [1, 2] for evento in eventos)


def test_lote_paralelo_grava_parcial_e_reconcilia(tmp_path, monkeypatch):
    pasta = tmp_path / "notas"
    pasta.mkdir()
    (pasta / "a.pdf").write_bytes(b"%PDF-1.4")
    (pasta / "b.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setitem(extrator.config.configs, "orchestration.jobs.folder", str(tmp_path / "jobs"))
    monkeypatch.setattr(extrator, "_write_execution_stats", lambda stats: str(tmp_path / "stats.json"))

    def fake_processar_pdf(pdf_file, senha=None, metrics_collector=None, origem=None):
        nome = os.path.basename(pdf_file) if isinstance(pdf_file, str) else pdf_file.name
        quantidade = "1" if nome.startswith("a") else "9"
        if metrics_collector is not None:
            metrics_collector.append(
                {
                    "file_name": nome,
                    "status": "success",
                    "page_count": 1,
                    "records_extracted": 1,
                    "elapsed_seconds": 0.0,
                    "pages": [],
                }
            )
        return [_op("04/05/2021", nome, quantidade, origem)]

    monkeypatch.setattr(extrator, "processar_pdf", fake_processar_pdf)

    df = analisar_pasta_orquestrada(str(pasta), sort_by="name", workers=2)

    assert list(df["Quantidade"]) == ["1"]
    parciais = sorted((tmp_path / "jobs").glob("*/*/*.json"))
    assert [path.name for path in parciais] == ["0000.json", "0001.json"]


@pytest.mark.parametrize(
    ("mode", "expected_mode", "expected_workers"),
    [("sequential", "sequential", 1), ("orchestrated", "orchestrated", 3)],
)
def test_execution_stats_record_processing_mode(tmp_path, monkeypatch, mode, expected_mode, expected_workers):
    pasta = tmp_path / "notas"
    pasta.mkdir()
    (pasta / "a.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(extrator, "stats_folder", str(tmp_path))
    monkeypatch.setitem(extrator.config.configs, "orchestration.jobs.folder", str(tmp_path / "jobs"))
    monkeypatch.setattr(extrator, "processar_pdf", lambda *args, **kwargs: [])
    stats_paths = []

    if mode == "sequential":
        extrator.analisar_pasta_ou_zip(str(pasta), stats_output_path=stats_paths)
    else:
        analisar_pasta_orquestrada(str(pasta), workers=3, stats_output_path=stats_paths)

    assert len(stats_paths) == 1
    with open(stats_paths[0], encoding="utf-8") as file:
        stats = json.load(file)
    assert stats["execution_mode"] == expected_mode
    assert stats["worker_count"] == expected_workers


def test_failed_orchestrated_stats_identify_mode_before_worker_count(tmp_path, monkeypatch):
    monkeypatch.setattr(extrator, "stats_folder", str(tmp_path))

    def fail(*args, **kwargs):
        raise RuntimeError("falha ao listar")

    monkeypatch.setattr(extrator, "montar_tarefas", fail)
    stats_paths = []
    analisar_pasta_orquestrada(str(tmp_path), stats_output_path=stats_paths)
    with open(stats_paths[0], encoding="utf-8") as file:
        stats = json.load(file)
    assert stats["status"] == "failed"
    assert stats["execution_mode"] == "orchestrated"
    assert stats["worker_count"] is None


@pytest.mark.parametrize("workers", [1, 2, 4])
def test_totais_das_metricas_por_execucao(tmp_path, monkeypatch, workers):
    pasta = tmp_path / "notas"
    pasta.mkdir()
    for indice in range(4):
        (pasta / f"{indice}.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(extrator, "stats_folder", str(tmp_path))
    monkeypatch.setattr(execution_stats, "STATS_DIR", tmp_path)
    monkeypatch.setitem(extrator.config.configs, "orchestration.jobs.folder", str(tmp_path / "jobs"))

    def fake_processar_pdf(pdf_file, senha=None, metrics_collector=None, origem=None):
        indice = int(os.path.basename(pdf_file).split(".")[0])
        metrics_collector.append({
            "file_name": os.path.basename(pdf_file),
            "status": "success",
            "page_count": indice + 1,
            "records_extracted": 1,
            "elapsed_seconds": 0.1,
            "pages": [],
        })
        return [_op(f"0{indice + 1}/05/2021", os.path.basename(pdf_file), "1", origem)]

    monkeypatch.setattr(extrator, "processar_pdf", fake_processar_pdf)
    stats_paths = []
    if workers == 1:
        df = extrator.analisar_pasta_ou_zip(str(pasta), stats_output_path=stats_paths)
    else:
        df = analisar_pasta_orquestrada(str(pasta), workers=workers, stats_output_path=stats_paths)

    assert len(df) == 4
    with open(stats_paths[0], encoding="utf-8") as file:
        stats = json.load(file)
    assert stats["execution_mode"] == ("sequential" if workers == 1 else "orchestrated")
    assert stats["worker_count"] == workers
    assert stats["totals"]["processed_files"] == 4
    assert stats["totals"]["failed_files"] == 0
    assert stats["totals"]["pages_processed"] == 10
    assert stats["totals"]["records_extracted"] == 4
    assert len(stats["files"]) == 4
    run = execution_stats.build_history_payload()["runs"][0]
    assert (run["processed_files"], run["pages_processed"], run["records_extracted"]) == (4, 10, 4)
    assert run["elapsed_seconds"] == stats["totals"]["elapsed_seconds"]
