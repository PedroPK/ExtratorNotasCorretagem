"""Mede código de leitura e dependências acrescentadas."""

import ast
import io
import tokenize
from pathlib import Path

SEM_CODIGO = {
    tokenize.COMMENT,
    tokenize.NL,
    tokenize.NEWLINE,
    tokenize.INDENT,
    tokenize.DEDENT,
    tokenize.ENCODING,
    tokenize.ENDMARKER,
}


def _faixa(no):
    return set(range(no.lineno, no.end_lineno + 1))


def _e_log(no):
    """logger.x(...) e sys.stderr.flush() não fazem parte da leitura."""
    if not (isinstance(no, ast.Expr) and isinstance(no.value, ast.Call)):
        return False
    return ast.unparse(no.value.func).startswith(("logger.", "sys.stderr."))


def _e_docstring(no):
    return (
        isinstance(no, ast.Expr)
        and isinstance(no.value, ast.Constant)
        and isinstance(no.value.value, str)
    )


def _nomes(no):
    if isinstance(no, ast.Assign):
        return {alvo.id for alvo in no.targets if isinstance(alvo, ast.Name)}
    return {getattr(no, "name", None)}


def contar_linhas(caminho, funcoes=None, trecho=None):
    texto = Path(caminho).read_text(encoding="utf-8")
    arvore = ast.parse(texto)
    linhas = set()
    for token in tokenize.generate_tokens(io.StringIO(texto).readline):
        if token.type not in SEM_CODIGO:
            linhas.update(range(token.start[0], token.end[0] + 1))
    for no in ast.walk(arvore):
        if _e_docstring(no) or _e_log(no):
            linhas -= _faixa(no)

    if funcoes is not None:
        escolhidas = set()
        for nome in funcoes:
            achados = [no for no in arvore.body if nome in _nomes(no)]
            if not achados:
                raise ValueError(f"não encontrado em {Path(caminho).name}: {nome}")
            for no in achados:
                escolhidas |= _faixa(no)
        linhas &= escolhidas
    if trecho is not None:
        linhas &= _linhas_do_trecho(texto, *trecho)
    return len(linhas)


def _linhas_do_trecho(texto, inicio, fim):
    posicoes = []
    for marca in (inicio, fim):
        achadas = [n for n, linha in enumerate(texto.splitlines(), 1) if marca in linha]
        if len(achadas) != 1:
            raise ValueError(f"a marca deve aparecer uma vez, apareceu {len(achadas)}: {marca}")
        posicoes.append(achadas[0])
    return set(range(posicoes[0], posicoes[1]))


def custo_dependencias(base, com_markitdown):
    novos = set(com_markitdown) - set(base)
    return {
        "pacotes": len(novos),
        "mb": round(sum(com_markitdown[nome] for nome in novos) / 1e6, 1),
    }
