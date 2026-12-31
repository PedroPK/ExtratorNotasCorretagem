"""Compara as operações que dois caminhos leram da mesma nota."""

from decimal import Decimal, InvalidOperation


def _numero(valor):
    try:
        return Decimal(str(valor))
    except InvalidOperation:
        return str(valor)


def _chave(op):
    return (
        op["Data"],
        op["Ticker"],
        op["Operação"],
        _numero(op["Quantidade"]),
        _numero(op["Preço"]),
    )


def _divergencia(tipo, atual, candidato):
    return {"tipo": tipo, "atual": atual, "candidato": candidato}


def comparar(atual, candidato):
    sobra_candidato = list(candidato)
    chaves = [_chave(op) for op in sobra_candidato]
    sobra_atual = []
    iguais = 0
    for op in atual:
        if _chave(op) in chaves:
            posicao = chaves.index(_chave(op))
            del chaves[posicao], sobra_candidato[posicao]
            iguais += 1
        else:
            sobra_atual.append(op)

    pares, so_atual = [], []
    for op in sobra_atual:
        par = next(
            (c for c in sobra_candidato if (c["Data"], c["Ticker"]) == (op["Data"], op["Ticker"])),
            None,
        )
        if par is None:
            so_atual.append(_divergencia("só no atual", op, None))
        else:
            # Remove pela identidade: operações repetidas são dicionários iguais.
            sobra_candidato = [c for c in sobra_candidato if c is not par]
            pares.append(_divergencia("valor diferente", op, par))
    so_candidato = [_divergencia("só no candidato", None, c) for c in sobra_candidato]
    return {"iguais": iguais, "divergencias": pares + so_atual + so_candidato}
