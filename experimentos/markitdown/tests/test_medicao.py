import pytest
from medicao import contar_linhas, custo_dependencias

CODIGO = '''"""Docstring do módulo."""

import re  # conta

PADRAO = re.compile(
    "x"
)


def uma(a):
    """Docstring
    de duas linhas."""
    # comentário
    logger.info(
        "log não conta"
    )
    b = a

    return b


def outra():
    # inicio
    c = 1
    # fim
    return c
'''


@pytest.fixture
def arquivo(tmp_path):
    caminho = tmp_path / "exemplo.py"
    caminho.write_text(CODIGO, encoding="utf-8")
    return caminho


def test_conta_so_codigo(arquivo):
    """TU-010"""
    assert contar_linhas(arquivo, funcoes=["uma"]) == 3
    assert contar_linhas(arquivo, funcoes=["uma", "PADRAO"]) == 6
    assert contar_linhas(arquivo, trecho=("# inicio", "# fim")) == 1
    assert contar_linhas(arquivo) == 10


def test_funcao_ou_marca_inexistente(arquivo):
    """TU-010"""
    with pytest.raises(ValueError):
        contar_linhas(arquivo, funcoes=["nao_existe"])
    with pytest.raises(ValueError):
        contar_linhas(arquivo, trecho=("# inicio", "# não existe"))


def test_custo_das_dependencias():
    """TU-011"""
    base = {"pdfplumber": 5_000_000}
    com = {"pdfplumber": 5_000_000, "markitdown": 1_000_000, "magika": 2_500_000}
    assert custo_dependencias(base, com) == {"pacotes": 2, "mb": 3.5}
    assert custo_dependencias(base, base) == {"pacotes": 0, "mb": 0.0}


def test_medir_codigo_do_projeto(monkeypatch):
    """TU-010"""
    import executar

    reais = executar.medir_codigo()
    leitura = executar.AQUI / "leitura.py"
    fonte = executar.RAIZ / "src" / "extratorNotasCorretagem.py"
    numero = contar_linhas(fonte, funcoes=["_normalize_number"])
    assert reais["candidato"] == contar_linhas(leitura) + numero
    funcoes = ["_extract_operations_from_text", "_is_likely_header", "_is_valid_data_row"]
    minimo = numero + contar_linhas(fonte, funcoes=funcoes)
    maximo = minimo + contar_linhas(fonte, funcoes=["processar_pdf"])
    assert minimo < reais["atual"] < maximo
    assert numero < reais["controle"] < reais["candidato"]


def test_medir_dependencias_do_projeto():
    """TU-011"""
    import executar

    base = executar._pacotes_do_extrator()
    novos = {n: t for n, t in executar._pacotes(["markitdown[pdf]"]).items() if n not in base}
    assert "markitdown" in novos and "pdfplumber" not in novos
    esperado = {"pacotes": len(novos), "mb": round(sum(novos.values()) / 1e6, 1)}
    assert executar.medir_dependencias() == esperado
    assert esperado["mb"] > 0
