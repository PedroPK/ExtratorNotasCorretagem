"""Compara o extrator atual com a leitura pelo MarkItDown no mesmo lote de notas."""

import argparse
import csv
import hashlib
import io
import logging
import os
import re
import sys
import time
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, distribution, distributions
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "src")]

import extratorNotasCorretagem as extrator  # noqa: E402
import pdfplumber  # noqa: E402
from comparacao import comparar  # noqa: E402
from conclusao import concluir  # noqa: E402
from leitura import NotaIlegivel, converter, ler_operacoes  # noqa: E402
from medicao import contar_linhas, custo_dependencias  # noqa: E402

SAIDA = RAIZ / "tmp" / "experimento-markitdown"
CAMINHOS = ("atual", "candidato", "controle")
CAMPOS = ("Data", "Ticker", "Operação", "Quantidade", "Preço")


# --- Os três caminhos -------------------------------------------------------


def _ler_atual(conteudo, senha, mapeamento):
    extrator.config.get_ticker_mapping = lambda: mapeamento
    metricas = []
    operacoes = extrator.processar_pdf(io.BytesIO(conteudo), senha, metricas)
    if not metricas:
        # processar_pdf só sai sem métricas quando não consegue abrir o PDF.
        raise NotaIlegivel("não abriu: senha ausente ou incorreta, ou PDF inválido")
    erros = [p for p in metricas[0]["pages"] if p.get("error")]
    if metricas[0]["error"] or erros:
        raise NotaIlegivel(f"erro no extrator, {len(erros)} página(s)")
    return operacoes


def _ler_candidato(conteudo, senha, mapeamento):
    return ler_operacoes(converter(conteudo, senha), mapeamento)


def _ler_controle(conteudo, senha, mapeamento):
    try:
        pdf = pdfplumber.open(io.BytesIO(conteudo), password=senha or "")
    except pdfplumber.utils.exceptions.PdfminerException:
        raise NotaIlegivel("senha ausente ou incorreta, ou PDF inválido") from None
    with pdf:
        texto = "\n".join(pagina.extract_text() for pagina in pdf.pages)
    return ler_operacoes(texto, mapeamento)


def processar_nota(conteudo, senha, mapeamento, ordem=0):
    """Passa a nota pelos três caminhos. A ordem gira para não favorecer nenhum."""
    leitores = {"atual": _ler_atual, "candidato": _ler_candidato, "controle": _ler_controle}
    giro = ordem % len(CAMINHOS)
    resultado = {}
    for nome in CAMINHOS[giro:] + CAMINHOS[:giro]:
        inicio = time.perf_counter()
        operacoes, falha = [], ""
        try:
            operacoes = leitores[nome](conteudo, senha, mapeamento)
        except NotaIlegivel as erro:
            falha = str(erro)
        except Exception as erro:  # uma nota não pode interromper o lote
            falha = f"erro inesperado: {type(erro).__name__}"
        resultado[nome] = {
            "operacoes": operacoes,
            "tempo": time.perf_counter() - inicio,
            "falha": falha,
        }
    return resultado


# --- Lote -------------------------------------------------------------------


def listar_notas(entrada):
    """Devolve (nome, arquivo, item do ZIP ou None)."""
    if entrada.is_dir():
        arquivos = sorted(entrada.iterdir())
    else:
        arquivos = [entrada]
    notas = []
    for arquivo in arquivos:
        if arquivo.suffix.lower() == ".pdf":
            notas.append((arquivo.name, str(arquivo), None))
        elif arquivo.suffix.lower() == ".zip":
            with zipfile.ZipFile(arquivo) as z:
                for item in sorted(z.namelist()):
                    if item.lower().endswith(".pdf"):
                        notas.append((f"{arquivo.name}/{item}", str(arquivo), item))
    return notas


def obter_senha():
    return os.environ.get("EXPERIMENTO_PDF_SENHA") or extrator.config.get_pdf_password()


def _tarefa(argumentos):
    ordem, (nome, arquivo, item), senha, mapeamento = argumentos
    logging.disable(logging.CRITICAL)
    try:
        if item is None:
            conteudo = Path(arquivo).read_bytes()
        else:
            with zipfile.ZipFile(arquivo) as z:
                conteudo = z.read(item)
    except Exception as erro:  # item corrompido no ZIP, cifrado ou sem permissão de leitura
        falha = {"operacoes": [], "tempo": 0.0, "falha": f"não foi lida: {type(erro).__name__}"}
        return nome, {caminho: falha for caminho in CAMINHOS}
    return nome, processar_nota(conteudo, senha, mapeamento, ordem)


def _aquecer():
    """Carrega o conversor antes de medir, para o início não pesar na primeira nota."""
    from leitura import _conversor

    _conversor()


def processar_lote(notas, senha, mapeamento, processos):
    tarefas = [(i, nota, senha, mapeamento) for i, nota in enumerate(notas)]
    if processos == 1:
        _aquecer()
        return [_tarefa(t) for t in tarefas]
    with ProcessPoolExecutor(processos, initializer=_aquecer) as executor:
        return list(executor.map(_tarefa, tarefas))


# --- Resultados -------------------------------------------------------------


def _linha_divergencia(nota, divergencia, repeticoes):
    linha = {"nota": nota, "tipo": divergencia["tipo"]}
    for lado in ("atual", "candidato"):
        op = divergencia[lado] or {}
        linha[f"pagina_{lado}"] = op.get("_pagina", "")
        for campo in CAMPOS:
            # Vírgula decimal: com ponto, o Excel em português leria 10.05 como data.
            linha[f"{campo}_{lado}"] = str(op.get(campo, "")).replace(".", ",")
    base = "|".join(str(v) for v in linha.values())
    repeticoes[base] += 1
    resumo = hashlib.sha256(f"{base}|{repeticoes[base]}".encode()).hexdigest()[:12]
    return {"id": f"d-{resumo}", **linha, "correto": ""}


def _respostas_anteriores(caminho):
    if not caminho.is_file():
        return {}
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        return {
            linha["id"]: (linha["correto"] or "").strip().lower()
            for linha in csv.DictReader(arquivo, delimiter=";")
        }


def _gravar_csv(caminho, campos, linhas):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as arquivo:
        saida = csv.DictWriter(arquivo, campos, delimiter=";")
        saida.writeheader()
        saida.writerows(linhas)


def medir_codigo():
    fonte = RAIZ / "src" / "extratorNotasCorretagem.py"
    leitura = AQUI / "leitura.py"
    numero = contar_linhas(fonte, funcoes=["_normalize_number"])
    abertura = contar_linhas(fonte, trecho=("# Tenta abrir com senha se fornecida", "with pdf:"))
    funcoes = ["_extract_operations_from_text", "_is_likely_header", "_is_valid_data_row"]
    pagina = contar_linhas(fonte, trecho=("# Extração da Data (procura", "if registros_pagina > 0:"))
    return {
        "atual": numero + abertura + contar_linhas(fonte, funcoes=funcoes) + pagina,
        "candidato": numero + contar_linhas(leitura),
        "controle": numero
        + abertura
        + contar_linhas(leitura, funcoes=["CABECALHO", "DATA", "OPERACAO", "ler_operacoes"]),
    }


def _normalizar(nome):
    return re.sub(r"[-_.]+", "-", nome).lower()


def _pacotes(requisitos):
    """Tamanho dos pacotes instalados que os requisitos alcançam."""
    pendentes, tamanhos = list(requisitos), {}
    while pendentes:
        requisito = pendentes.pop()
        partes = re.match(r"\s*([\w.-]+)\s*(?:\[([^\]]*)\])?", requisito)
        nome = _normalizar(partes[1])
        extras = {e.strip() for e in (partes[2] or "").split(",") if e.strip()}
        chave = (nome, tuple(sorted(extras)))
        if chave in tamanhos:
            continue
        try:
            pacote = distribution(nome)
        except PackageNotFoundError:
            continue
        arquivos = (Path(pacote.locate_file(a)) for a in pacote.files or [])
        tamanhos[chave] = sum(a.stat().st_size for a in arquivos if a.is_file())
        for dependencia in pacote.requires or []:
            extra = re.search(r"extra\s*==\s*['\"]([^'\"]+)", dependencia)
            if extra is None or extra[1] in extras:
                pendentes.append(dependencia.split(";")[0])
    return {nome: tamanho for (nome, _), tamanho in tamanhos.items()}


def pasta_principal():
    """Pasta do repositório que tem o .venv, mesmo quando isto roda em um worktree."""
    git = RAIZ / ".git"
    if git.is_file():
        return (RAIZ / git.read_text(encoding="utf-8").split(":", 1)[1].strip()).resolve().parents[2]
    return RAIZ


def _pacotes_do_extrator():
    """O que o extrator já tem: o .venv dele ou, na falta, o que o requirements alcança."""
    pastas = list((pasta_principal() / ".venv").glob("[Ll]ib/**/site-packages"))
    if pastas:
        instalados = distributions(path=[str(p) for p in pastas])
        return {_normalizar(pacote.metadata["Name"]): 0 for pacote in instalados}
    texto = (RAIZ / "resouces" / "requirements.txt").read_text(encoding="utf-8")
    return _pacotes(linha for linha in texto.splitlines() if linha.strip())


@lru_cache(maxsize=1)
def medir_dependencias():
    return custo_dependencias(_pacotes_do_extrator(), _pacotes(["markitdown[pdf]"]))


def _resumir(totais, falhas, tipos, linhas, dependencias, conclusao):
    tabela = "\n".join(
        f"| {nome} | {totais[nome]['operacoes']} | {totais[nome]['iguais']} "
        f"| {totais[nome]['divergencias']} | {totais[nome]['tempo']:.1f} s | {linhas[nome]} |"
        for nome in CAMINHOS
    )
    criterios = "\n".join(
        f"| {c['numero']}. {c['criterio']} | {c['valor']} | {c['situacao']} |"
        for c in conclusao["criterios"]
    )
    lista_falhas = "\n".join(f"- {n} nota(s): {motivo}" for motivo, n in falhas.items())
    lista_tipos = "\n".join(f"- {tipo}: {n}" for tipo, n in tipos.items())
    return f"""# Resumo do experimento com o MarkItDown

**Decisão: {conclusao["decisao"]}**

Notas no lote: {totais["notas"]}. Comparadas: {totais["comparadas"]}.

| Caminho | Operações | Iguais ao atual | Divergências | Tempo | Linhas de código |
| --- | --- | --- | --- | --- | --- |
{tabela}

| Critério | Valor | Situação |
| --- | --- | --- |
{criterios}

Mais rápido que o atual: {"sim" if conclusao["mais_rapido"] else "não"}.
O MarkItDown acrescenta {dependencias["pacotes"]} pacotes e {dependencias["mb"]} MB.

## Divergências do MarkItDown

{lista_tipos or "Nenhuma."}

## Falhas

{lista_falhas or "Nenhuma."}
"""


def gravar(resultados):
    SAIDA.mkdir(parents=True, exist_ok=True)
    arquivo_divergencias = SAIDA / "divergencias.csv"
    respostas = _respostas_anteriores(arquivo_divergencias)

    totais = {nome: Counter() for nome in CAMINHOS}
    totais.update(notas=len(resultados), comparadas=0)
    falhas, tipos, repeticoes = Counter(), Counter(), Counter()
    linhas_notas, linhas_divergencias = [], []
    for nome, caminhos in resultados:
        atual = caminhos["atual"]["operacoes"]
        contra = {c: comparar(atual, caminhos[c]["operacoes"]) for c in CAMINHOS}
        com_falha = {c: caminhos[c]["falha"] for c in CAMINHOS if caminhos[c]["falha"]}
        texto_falha = "; ".join(f"{c}: {motivo}" for c, motivo in com_falha.items())
        if com_falha:
            falhas[texto_falha] += 1
        if len(com_falha) < len(CAMINHOS):
            totais["comparadas"] += 1
            for c in CAMINHOS:
                totais[c]["operacoes"] += len(caminhos[c]["operacoes"])
                totais[c]["iguais"] += contra[c]["iguais"]
                totais[c]["divergencias"] += len(contra[c]["divergencias"])
                totais[c]["tempo"] += caminhos[c]["tempo"]
        for divergencia in contra["candidato"]["divergencias"]:
            linha = _linha_divergencia(nome, divergencia, repeticoes)
            linha["correto"] = respostas.get(linha["id"], "")
            linhas_divergencias.append(linha)
            tipos[divergencia["tipo"]] += 1
        linhas_notas.append(
            {
                "nota": nome,
                **{c: len(caminhos[c]["operacoes"]) for c in CAMINHOS},
                "iguais": contra["candidato"]["iguais"],
                "divergencias": len(contra["candidato"]["divergencias"]),
                "divergencias_controle": len(contra["controle"]["divergencias"]),
                **{f"tempo_{c}": f"{caminhos[c]['tempo']:.3f}" for c in CAMINHOS},
                "falha": texto_falha,
            }
        )

    _gravar_csv(SAIDA / "notas.csv", list(linhas_notas[0]), linhas_notas)
    modelo = _linha_divergencia("", {"tipo": "", "atual": None, "candidato": None}, Counter())
    _gravar_csv(arquivo_divergencias, list(modelo), linhas_divergencias)

    linhas = medir_codigo()
    medidas = {
        "operacoes_atual": totais["atual"]["operacoes"],
        "linhas_atual": linhas["atual"],
        "linhas_candidato": linhas["candidato"],
        "tempo_atual": totais["atual"]["tempo"],
        "tempo_candidato": totais["candidato"]["tempo"],
    }
    conclusao = concluir(medidas, [linha["correto"] for linha in linhas_divergencias])
    resumo = _resumir(totais, falhas, tipos, linhas, medir_dependencias(), conclusao)
    (SAIDA / "resumo.md").write_text(resumo, encoding="utf-8")
    return resumo


def main(argumentos=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path, help="pasta ou ZIP com as notas")
    parser.add_argument("--mapeamento", type=Path, help="arquivo descrição=ticker")
    parser.add_argument("--processos", type=int, default=4)
    args = parser.parse_args(argumentos)

    if not args.entrada.exists():
        print("Entrada não encontrada.", file=sys.stderr)
        return 2
    notas = listar_notas(args.entrada)
    if not notas:
        print("Nenhum PDF na entrada.", file=sys.stderr)
        return 2

    if args.mapeamento:
        linhas = args.mapeamento.read_text(encoding="utf-8").splitlines()
        pares = (li.split("=", 1) for li in linhas if "=" in li and not li.startswith("#"))
        mapeamento = {nome.strip(): ticker.strip() for nome, ticker in pares}
    else:
        mapeamento = extrator.config.get_ticker_mapping()

    resultados = processar_lote(notas, obter_senha(), mapeamento, max(1, args.processos))
    try:
        print(gravar(resultados))
    except ValueError as erro:
        print(f"Sem conclusão: {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
