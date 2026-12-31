import csv
import zipfile

import executar
import pytest
from conftest import SENHA, gerar_pdf

LINHA = "1-BOVESPA C VISTA PETROBRAS PN N2 100 10,00 1.000,00 D"


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPERIMENTO_PDF_SENHA", "")
    monkeypatch.setattr(executar, "SAIDA", tmp_path / "saida")
    entrada = tmp_path / "notas"
    entrada.mkdir()
    return entrada


def ler(nome):
    with open(executar.SAIDA / nome, encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


def rodar(entrada):
    return executar.main([str(entrada), "--processos", "1"])


def test_lote_com_falhas(ambiente, nota):
    """TU-014"""
    (ambiente / "a-boa.pdf").write_bytes(nota)
    (ambiente / "b-invalida.pdf").write_bytes(b"nada")
    (ambiente / "c-protegida.pdf").write_bytes(gerar_pdf([("10/01/2024", [LINHA])], SENHA))
    assert rodar(ambiente) == 0
    boa, invalida, protegida = ler("notas.csv")
    assert (boa["atual"], boa["candidato"], boa["controle"]) == ("2", "2", "2")
    assert (boa["iguais"], boa["divergencias"], boa["falha"]) == ("2", "0", "")
    assert "PDF inválido" in invalida["falha"]
    assert "senha ausente ou incorreta" in protegida["falha"]


def test_pasta_e_zip(ambiente, nota, tmp_path):
    """TU-014"""
    with zipfile.ZipFile(ambiente / "lote.zip", "w") as z:
        z.writestr("sub/x.pdf", nota)
        z.writestr("Y.PDF", nota)
    (ambiente / "z.pdf").write_bytes(nota)
    assert rodar(ambiente) == 0
    assert len(ler("notas.csv")) == 3
    assert rodar(ambiente / "lote.zip") == 0
    assert len(ler("notas.csv")) == 2


def test_falha_so_no_candidato(ambiente, nota, monkeypatch):
    """TU-014"""

    def quebra(*args):
        raise executar.NotaIlegivel("PDF inválido")

    monkeypatch.setattr(executar, "converter", quebra)
    (ambiente / "a.pdf").write_bytes(nota)
    assert rodar(ambiente) == 0
    assert [d["tipo"] for d in ler("divergencias.csv")] == ["só no atual"] * 2


def test_origem_da_senha(ambiente, monkeypatch):
    """TU-014"""
    monkeypatch.setattr(executar.extrator.config, "get_pdf_password", lambda: "da-config")
    assert executar.obter_senha() == "da-config"
    monkeypatch.setenv("EXPERIMENTO_PDF_SENHA", SENHA)
    assert executar.obter_senha() == SENHA
    (ambiente / "a.pdf").write_bytes(gerar_pdf([("10/01/2024", [LINHA])], SENHA))
    assert rodar(ambiente) == 0
    nota = ler("notas.csv")[0]
    assert (nota["atual"], nota["candidato"], nota["falha"]) == ("1", "1", "")


def test_entrada_sem_pdf(ambiente, capsys):
    """TU-015"""
    assert rodar(ambiente) == 2
    assert "Nenhum PDF" in capsys.readouterr().err
    assert rodar(ambiente / "nao-existe") == 2
    assert "não encontrada" in capsys.readouterr().err


def test_mantem_respostas(ambiente, nota, monkeypatch):
    """TU-015"""
    monkeypatch.setattr(executar, "converter", lambda *a: "")
    (ambiente / "a.pdf").write_bytes(nota)
    rodar(ambiente)
    caminho = executar.SAIDA / "divergencias.csv"
    texto = caminho.read_text(encoding="utf-8-sig").splitlines()
    texto[1] += "atual"
    caminho.write_text("\n".join(texto), encoding="utf-8-sig")
    rodar(ambiente)
    assert [d["correto"] for d in ler("divergencias.csv")] == ["atual", ""]
    assert "não adotar" in (executar.SAIDA / "resumo.md").read_text(encoding="utf-8")


def test_resumo_sem_dados_pessoais(ambiente, monkeypatch):
    """TU-016"""
    monkeypatch.setenv("EXPERIMENTO_PDF_SENHA", SENHA)
    monkeypatch.setattr(executar, "converter", lambda *a: "")
    (ambiente / "nome-sigiloso.pdf").write_bytes(gerar_pdf([("10/01/2024", [LINHA])], SENHA))
    (ambiente / "outro-sigiloso.pdf").write_bytes(b"nada")
    rodar(ambiente)
    resumo = (executar.SAIDA / "resumo.md").read_text(encoding="utf-8")
    for proibido in ("sigiloso", "PETR4", "PETROBRAS", "10/01/2024", SENHA):
        assert proibido not in resumo
    assert "Falhas" in resumo


def test_item_corrompido_no_zip(ambiente, nota):
    """TU-014"""
    caminho = ambiente / "lote.zip"
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("a.pdf", nota)
        z.writestr("b.pdf", b"MARCA" * 20)
    caminho.write_bytes(caminho.read_bytes().replace(b"MARCA", b"OUTRA", 1))
    assert rodar(caminho) == 0
    boa, corrompida = ler("notas.csv")
    assert (boa["atual"], boa["falha"]) == ("2", "")
    assert "BadZipFile" in corrompida["falha"]
    resumo = (executar.SAIDA / "resumo.md").read_text(encoding="utf-8")
    assert "Notas no lote: 2. Comparadas: 1." in resumo


def test_erro_inesperado_nao_interrompe(ambiente, nota, monkeypatch):
    """TU-014"""

    def quebra(*args):
        raise RuntimeError("detalhe")

    monkeypatch.setattr(executar, "converter", quebra)
    (ambiente / "a.pdf").write_bytes(nota)
    assert rodar(ambiente) == 0
    assert "erro inesperado: RuntimeError" in ler("notas.csv")[0]["falha"]


def test_execucao_paralela(ambiente, nota):
    """TU-014"""
    for nome in "ab":
        (ambiente / f"{nome}.pdf").write_bytes(nota)
    assert executar.main([str(ambiente), "--processos", "2"]) == 0
    assert [n["iguais"] for n in ler("notas.csv")] == ["2", "2"]


def test_ordem_alterna_e_tempo_e_somado(ambiente, monkeypatch):
    """TU-014"""
    ordem = []
    relogio = iter(range(1000))
    monkeypatch.setattr(executar.time, "perf_counter", lambda: next(relogio))
    for nome in executar.CAMINHOS:
        monkeypatch.setattr(executar, f"_ler_{nome}", lambda *a, n=nome: ordem.append(n) or [])
    resultados = [("n", executar.processar_nota(b"", None, {}, i)) for i in range(3)]
    assert [ordem[i] for i in (0, 3, 6)] == list(executar.CAMINHOS)

    op = {"Data": "d", "Ticker": "T", "Operação": "C", "Quantidade": "1", "Preço": "1"}
    for i, (_, caminhos) in enumerate(resultados):
        for nome in executar.CAMINHOS:
            caminhos[nome].update(operacoes=[op], tempo=1.0 + i)
    resumo = executar.gravar(resultados)
    linhas = executar.medir_codigo()
    assert f"| atual | 3 | 3 | 0 | 6.0 s | {linhas['atual']} |" in resumo
    assert f"| candidato | 3 | 3 | 0 | 6.0 s | {linhas['candidato']} |" in resumo


def test_erro_de_pagina_do_extrator_e_falha(monkeypatch):
    """TU-014"""

    def com_erro(pdf, senha, metricas):
        metricas.append({"error": None, "pages": [{"error": "x"}]})
        return []

    monkeypatch.setattr(executar.extrator, "processar_pdf", com_erro)
    with pytest.raises(executar.NotaIlegivel, match="1 página"):
        executar._ler_atual(b"", None, {})


def test_mapeamento_e_pagina_da_divergencia(ambiente, tmp_path, monkeypatch):
    """TU-015"""
    linha = "1-BOVESPA C VISTA ZZQXW KJHGF 100 10,00 1.000,00 D"
    (ambiente / "a.pdf").write_bytes(gerar_pdf([("10/01/2024", []), ("11/01/2024", [linha])]))
    mapa = tmp_path / "mapa.properties"
    mapa.write_text("# comentário\nZZQXW KJHGF=ZZQX3\n", encoding="utf-8")
    monkeypatch.setattr(executar, "converter", lambda *a: "")
    argumentos = [str(ambiente), "--processos", "1", "--mapeamento", str(mapa)]
    assert executar.main(argumentos) == 0
    divergencia = ler("divergencias.csv")[0]
    assert (divergencia["Ticker_atual"], divergencia["pagina_atual"]) == ("ZZQX3", "2")
