import socket

import pytest
from conftest import SENHA, gerar_pdf
from leitura import NotaIlegivel, converter, ler_operacoes

CABECALHO = "Nr. nota Folha Data pregão\n999 1 10/01/2024\n"
MAPA = {"PETROBRAS PN": "PETR4", "VALE ON": "VALE3"}
PETR = "1-BOVESPA C VISTA PETROBRAS PN N2 100 10,00 1.000,00 D"


def resumo(texto):
    return [
        (o["Data"], o["Ticker"], o["Operação"], o["Quantidade"], o["Preço"], o["_pagina"])
        for o in ler_operacoes(texto, MAPA)
    ]


def test_converte_nota_aberta(nota):
    """TU-001"""
    texto = converter(nota)
    assert "PETROBRAS PN" in texto and "VALE ON" in texto and "11/01/2024" in texto


def test_converte_nota_com_senha():
    """TU-001"""
    pdf = gerar_pdf([("10/01/2024", [PETR])], senha=SENHA)
    assert "PETROBRAS" in converter(pdf, SENHA)


@pytest.mark.parametrize("senha", [None, "", "outra-senha"])
def test_senha_ausente_ou_errada(senha):
    """TU-002"""
    pdf = gerar_pdf([("10/01/2024", [PETR])], senha=SENHA)
    with pytest.raises(NotaIlegivel) as erro:
        converter(pdf, senha)
    assert str(erro.value) == "senha ausente ou incorreta"


@pytest.mark.parametrize("conteudo", [b"", b"isto nao e um pdf", b"%PDF-1.4 truncado"])
def test_conteudo_que_nao_e_pdf(conteudo):
    """TU-002"""
    with pytest.raises(NotaIlegivel, match="^PDF inválido$"):
        converter(conteudo, "qualquer")


def test_converte_sem_rede(nota, monkeypatch):
    """TU-003"""

    def bloqueada(*args, **kwargs):
        raise AssertionError("tentou usar a rede")

    monkeypatch.setattr(socket.socket, "connect", bloqueada)
    monkeypatch.setattr(socket.socket, "connect_ex", bloqueada)
    monkeypatch.setattr(socket, "getaddrinfo", bloqueada)
    assert "PETROBRAS PN" in converter(nota)


@pytest.mark.parametrize(
    "linha",
    [
        PETR,
        "| 1-BOVESPA | C VISTA |  | PETROBRAS   PN N2 |  | 100 | 10,00 | 1.000,00 D |",
        "|1-BOVESPA C|VISTA PETROBRAS PN|N2 100|10,00 1.000,00|D|",
        "B3 RV LISTADO C VISTA PETROBRAS PN N2 100 10,00 1.000,00 D",
    ],
)
def test_le_linhas_de_negocio(linha):
    """TU-004"""
    assert resumo(CABECALHO + linha) == [("10/01/2024", "PETR4", "C", "100", "10.00", 1)]


def test_data_e_pagina():
    """TU-005"""
    segunda = (
        "| Nr. nota | Folha | Data pregão |\n| --- | --- | --- |\n| 999 | 2 | 11/01/2024 |\n"
        "Validade 31/12/2030\n"
    )
    venda = "1-BOVESPA V VISTA VALE ON 5 60,50 302,50 C\n"
    assert resumo(CABECALHO + PETR + "\n" + segunda + venda) == [
        ("10/01/2024", "PETR4", "C", "100", "10.00", 1),
        ("11/01/2024", "VALE3", "V", "5", "60.50", 2),
    ]


def test_quantidade_com_milhar():
    """TU-006"""
    linha = "1-BOVESPA C VISTA PETROBRAS PN 1.000 1.010,50 1.010.500,00 D"
    assert resumo(CABECALHO + linha)[0][3:5] == ("1000", "1010.50")


def test_mantem_repetidas_e_duas_na_linha():
    """TU-006"""
    assert len(resumo(CABECALHO + PETR + "\n" + PETR)) == 2
    assert len(resumo(CABECALHO + PETR + " " + PETR)) == 2


@pytest.mark.parametrize(
    "linha",
    [
        "1-BOVESPA C FRACIONARIO 01/00 PETROBRAS PN N2 3 10,00 30,00 D",
        "1-BOVESPA C FRACIONARIO PETROBRAS PN N2 # 3 10,00 30,00 D",
        "1-BOVESPA C FRACIONARIO PETROBRAS PN N2 #2 3 10,00 30,00 D",
    ],
)
def test_prazo_e_observacao_opcionais(linha):
    """TU-006"""
    assert resumo(CABECALHO + linha) == [("10/01/2024", "PETR4", "C", "3", "10.00", 1)]


@pytest.mark.parametrize(
    "texto",
    [
        "",
        CABECALHO + "| Resumo dos Negócios | Vendas à vista | 1.000,00 |",
        CABECALHO + "1-BOVESPA C VISTA ZZQXW KJHGF 100 10,00 1.000,00 D",
        PETR,
    ],
)
def test_descarta_o_que_nao_e_operacao(texto):
    """TU-007"""
    assert resumo(texto) == []


def test_plugins_desligados(monkeypatch):
    """TU-003"""
    import leitura

    pedidos = []
    monkeypatch.setattr(leitura, "MarkItDown", lambda **kw: pedidos.append(kw))
    leitura._conversor.cache_clear()
    leitura._conversor()
    leitura._conversor.cache_clear()
    assert pedidos == [{"enable_plugins": False}]


def test_nao_grava_a_copia_sem_senha():
    """TU-001"""
    import sys

    converter(gerar_pdf([("10/01/2024", [PETR])]))  # carrega o conversor antes de vigiar
    pdf = gerar_pdf([("10/01/2024", [PETR])], senha=SENHA)
    gravados, vigiando = [], [True]

    def vigia(evento, args):
        if vigiando[0] and evento == "open":
            modo, opcoes = args[1], args[2]
            if any(m in (modo or "") for m in "wax+") or (opcoes or 0) & 3:
                gravados.append(args[0])

    sys.addaudithook(vigia)
    try:
        assert "PETROBRAS" in converter(pdf, SENHA)
    finally:
        vigiando[0] = False
    assert gravados == []
