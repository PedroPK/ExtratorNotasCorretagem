import re
from importlib.metadata import version

from conftest import EXPERIMENTO, RAIZ


def test_src_nao_cita_o_experimento():
    """TU-017"""
    arquivos = [*(RAIZ / "src").rglob("*.py"), RAIZ / "resouces" / "requirements.txt"]
    assert len(arquivos) > 1
    for arquivo in arquivos:
        texto = arquivo.read_text(encoding="utf-8", errors="replace").lower()
        assert "markitdown" not in texto and "experimentos" not in texto, arquivo


def test_mesma_versao_do_pdfplumber():
    """TU-017"""
    fixado = re.search(
        r"^pdfplumber==(\S+)", (EXPERIMENTO / "requirements.txt").read_text("utf-8"), re.M
    )[1]
    assert version("pdfplumber") == fixado
    # O .venv do extrator fica na raiz, ou na pasta principal quando isto é um worktree.
    git = RAIZ / ".git"
    principal = RAIZ
    if git.is_file():
        principal = (RAIZ / git.read_text().split(":", 1)[1].strip()).resolve().parents[2]
    instalados = list((principal / ".venv").glob("[Ll]ib/**/pdfplumber-*.dist-info"))
    if instalados:
        assert instalados[0].name == f"pdfplumber-{fixado}.dist-info"
