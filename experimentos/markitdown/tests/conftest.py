"""Notas fictícias em PDF, geradas na hora."""

import io
import sys
from pathlib import Path

import pytest

EXPERIMENTO = Path(__file__).resolve().parents[1]
RAIZ = EXPERIMENTO.parents[1]
sys.path[:0] = [str(EXPERIMENTO), str(RAIZ / "src")]

SENHA = "segredo-ficticio"


def gerar_pdf(paginas, senha=None):
    """paginas: lista de (data, [linhas de negócio])."""
    from reportlab.lib.pdfencrypt import StandardEncryption
    from reportlab.pdfgen.canvas import Canvas

    saida = io.BytesIO()
    protecao = StandardEncryption(senha, ownerPassword="dono", strength=128) if senha else None
    tela = Canvas(saida, encrypt=protecao)
    tela.setFont("Helvetica", 8)
    for data, linhas in paginas:
        tela.setFont("Helvetica", 8)
        tela.drawString(400, 800, "Nr. nota Folha Data pregão")
        tela.drawString(400, 785, f"999 1 {data}")
        tela.drawString(30, 760, "Q Negociação C/V Tipo mercado Prazo Especificação do título D/C")
        for i, linha in enumerate(linhas):
            tela.drawString(30, 740 - 15 * i, linha)
        # Quadros da nota real. Sem colunas assim, o MarkItDown troca de motor (ver README).
        for i in range(12):
            for x, texto in ((30, f"Resumo {i}"), (200, "0,00"), (330, f"Taxa {i}"), (480, "0,00")):
                tela.drawString(x, 500 - 15 * i, texto)
        tela.showPage()
    tela.save()
    return saida.getvalue()


@pytest.fixture
def nota():
    return gerar_pdf(
        [
            ("10/01/2024", ["1-BOVESPA C VISTA PETROBRAS PN N2 100 10,00 1.000,00 D"]),
            ("11/01/2024", ["1-BOVESPA V FRACIONARIO VALE ON NM 5 60,50 302,50 C"]),
        ]
    )
