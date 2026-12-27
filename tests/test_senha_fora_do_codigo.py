"""A senha de PDF não fica no código: os scripts de validação usam a da configuração."""

import ast
import os
import runpy
import sys
import zipfile
from io import BytesIO
from pathlib import Path

import pdfplumber
import pytest

import config
import extratorNotasCorretagem  # noqa: F401  (carregado antes das simulações)

ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS = ["debug_simple.py", "debug_validation.py", "test_pdf_extract.py"]
SENHA_SIMULADA = "senha-simulada-da-configuracao"


def _linhas_com_senha_literal(path: Path) -> list:
    """Devolve só os números das linhas, para nunca exibir o valor encontrado."""
    linhas = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.keyword):
            nomes = [node.arg or ""]
        elif isinstance(node, ast.Assign):
            nomes = [alvo.id for alvo in node.targets if isinstance(alvo, ast.Name)]
        else:
            continue
        sobre_senha = any("password" in nome or "senha" in nome for nome in nomes)
        if sobre_senha and isinstance(node.value, ast.Constant) and node.value.value:
            linhas.append(node.value.lineno)
    return linhas


class _PdfSimulado:
    def __init__(self):
        self.pages = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class _ZipSimulado:
    def __init__(self, *_args, **_kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def namelist(self):
        return ["nota.pdf"]

    def open(self, _name):
        return BytesIO(b"%PDF-1.4\n")


class _ConfigSimulada:
    def get_pdf_password(self):
        return SENHA_SIMULADA


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_nao_tem_senha_literal(script):
    path = ROOT_DIR / "src" / "validations" / script

    assert _linhas_com_senha_literal(path) == []


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_usa_a_senha_da_configuracao(script, monkeypatch):
    recebidas = []

    def abrir(_arquivo, password=None):
        if password is None:
            raise ValueError("PDF protegido")
        recebidas.append(password)
        return _PdfSimulado()

    monkeypatch.setattr(config, "_config_instance", _ConfigSimulada())
    monkeypatch.setattr(pdfplumber, "open", abrir)
    monkeypatch.setattr(zipfile, "ZipFile", _ZipSimulado)
    monkeypatch.setattr(os, "listdir", lambda _path: ["notas.zip"])
    monkeypatch.setattr("sys.path", list(sys.path))

    runpy.run_path(str(ROOT_DIR / "src" / "validations" / script), run_name="__main__")

    assert recebidas == [SENHA_SIMULADA]


def test_application_properties_tem_pdf_password_vazio():
    linhas = (ROOT_DIR / "resouces" / "application.properties").read_text(encoding="utf-8")
    valores = [
        linha.split("=", 1)[1].strip()
        for linha in linhas.splitlines()
        if linha.strip().startswith("pdf.password")
    ]

    assert [len(valor) for valor in valores] == [0]
