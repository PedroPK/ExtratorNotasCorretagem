"""Lê operações de notas de corretagem a partir do Markdown do MarkItDown."""

import io
import re
from functools import lru_cache

import pypdfium2
import pypdfium2.raw as pdfium
from extratorNotasCorretagem import _extract_ticker_from_cells, _normalize_number
from markitdown import MarkItDown, StreamInfo

CABECALHO = re.compile(r"Data preg", re.IGNORECASE)
DATA = re.compile(r"\b\d{2}/\d{2}/\d{4}\b")
OPERACAO = re.compile(
    r"(?:1-BOVESPA|B3 RV LISTADO) ([CV]) \S+ (.+?) (\d[\d.]*) ([\d.]+,\d+) [\d.]+,\d+ [DC]\b"
)


class NotaIlegivel(Exception):
    """A nota não pôde ser aberta. A mensagem nunca traz a senha."""


@lru_cache(maxsize=1)
def _conversor():
    return MarkItDown(enable_plugins=False)


def _sem_protecao(conteudo, senha):
    """Devolve o PDF pronto para o MarkItDown, que não aceita senha."""
    try:
        with pypdfium2.PdfDocument(conteudo):
            return conteudo
    except pypdfium2.PdfiumError as erro:
        if erro.err_code != pdfium.FPDF_ERR_PASSWORD:
            raise NotaIlegivel("PDF inválido") from None
    try:
        with pypdfium2.PdfDocument(conteudo, password=senha or "") as pdf:
            aberto = io.BytesIO()
            pdf.save(aberto, flags=pdfium.FPDF_REMOVE_SECURITY)
            return aberto.getvalue()
    except pypdfium2.PdfiumError:
        raise NotaIlegivel("senha ausente ou incorreta") from None


def converter(conteudo, senha=None):
    aberto = io.BytesIO(_sem_protecao(conteudo, senha))
    return _conversor().convert_stream(aberto, stream_info=StreamInfo(extension=".pdf")).markdown


def ler_operacoes(texto, mapeamento):
    operacoes = []
    pagina, data = 0, None
    for linha in texto.splitlines():
        linha = " ".join(linha.replace("|", " ").split())
        if CABECALHO.search(linha):
            pagina, data = pagina + 1, None
        if pagina and not data and (achada := DATA.search(linha)):
            data = achada[0]
        if not data:
            continue
        for operacao, ativo, quantidade, preco in OPERACAO.findall(linha):
            ticker = _extract_ticker_from_cells([ativo], mapeamento)
            if ticker:
                operacoes.append(
                    {
                        "Data": data,
                        "Ticker": ticker,
                        "Operação": operacao,
                        "Quantidade": quantidade.replace(".", ""),
                        "Preço": _normalize_number(preco),
                        "_pagina": pagina,
                    }
                )
    return operacoes
