from comparacao import comparar


def op(ticker="PETR4", qtd="100", preco="10.00", cv="C", data="10/01/2024", pagina=1):
    return {
        "Data": data,
        "Ticker": ticker,
        "Operação": cv,
        "Quantidade": qtd,
        "Preço": preco,
        "_pagina": pagina,
    }


def test_iguais_e_repeticoes():
    """TU-008"""
    assert comparar([op(preco="10")], [op(preco="10.00")]) == {"iguais": 1, "divergencias": []}
    resultado = comparar([op(), op()], [op(preco="10.0")])
    assert resultado["iguais"] == 1
    assert [d["tipo"] for d in resultado["divergencias"]] == ["só no atual"]
    assert comparar([op(qtd="")], [op(qtd="")])["iguais"] == 1
    assert comparar([], []) == {"iguais": 0, "divergencias": []}


def test_tipos_de_divergencia():
    """TU-009"""
    atual = [op(preco="10.00"), op("VALE3", pagina=2)]
    candidato = [op(preco="11.00", pagina=3), op("ITUB4")]
    divergencias = comparar(atual, candidato)["divergencias"]
    assert [d["tipo"] for d in divergencias] == [
        "valor diferente",
        "só no atual",
        "só no candidato",
    ]
    assert divergencias[0]["atual"]["Preço"] == "10.00"
    assert divergencias[0]["candidato"]["Preço"] == "11.00"
    assert divergencias[0]["candidato"]["_pagina"] == 3
    assert divergencias[1]["candidato"] is None
    assert divergencias[2]["atual"] is None


def test_cada_campo_da_chave_conta():
    """TU-008"""
    for diferente in (op(data="11/01/2024"), op(cv="V"), op("VALE3"), op(qtd="1"), op(preco="1")):
        assert comparar([op()], [diferente])["iguais"] == 0


def test_par_exige_mesma_data_e_preserva_repetidas():
    """TU-009"""
    tipos = [d["tipo"] for d in comparar([op()], [op(data="11/01/2024")])["divergencias"]]
    assert tipos == ["só no atual", "só no candidato"]
    repetidas = [op(preco="11.00"), op(preco="11.00")]
    tipos = [d["tipo"] for d in comparar([op()], repetidas)["divergencias"]]
    assert tipos == ["valor diferente", "só no candidato"]
