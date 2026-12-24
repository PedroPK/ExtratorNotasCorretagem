# Stack tecnológico

## Linguagem e runtime

| Item | Versão observada | Uso |
| --- | --- | --- |
| Python | 3.8+ (`target-version = py38` no Ruff/Black; README pede 3.8+) | Toda a aplicação |
| pip + venv | `.venv` local | Instalação |

Não há `Cargo.toml`, `package.json` de aplicação, Docker nem manifests Kubernetes no código atual.

## Frameworks

| Nome | Restrição em `requirements.txt` | Uso |
| --- | --- | --- |
| FastAPI | `>=0.115.0` | `webapp.py`, `stats_webapp.py` |
| uvicorn | `>=0.30.0` | Servidor ASGI |
| python-multipart | `>=0.0.9` | Upload |

A UI é HTML/CSS/JS embutido nas strings `HTML_PAGE`.

## Bibliotecas de domínio

| Nome | Restrição | Uso |
| --- | --- | --- |
| pdfplumber | `>=0.10.3` | Texto e tabelas dos PDFs |
| pandas | `>=2.0.0` | DataFrame, CSV, JSON, Excel |
| openpyxl | `>=3.0.0` | Engine XLSX |
| tqdm | `>=4.65.0` | Declarado; progresso da CLI é barra própria |
| requests | `>=2.25.1` | Busca de ticker |
| pillow | `>=10.0.0` | Imagem do extrato |
| rapidocr | `>=3.0.0` | OCR (`Rec.lang_type`: `pt`) |
| onnxruntime | `>=1.17.0` | Inferência do OCR |
| httpx | `>=0.27.0` | Testes HTTP |

Stdlib relevante: `argparse`, `zipfile`, `logging`, `difflib`, `concurrent.futures`, `threading`, `json`, `signal`.

## Qualidade e testes

| Ferramenta | Config | Uso |
| --- | --- | --- |
| pytest | `pytest.ini`, `pyproject.toml` | Suíte em `tests/` |
| pytest-cov | `requirements.txt`, `pytest.ini` | Cobertura de `src` |
| Playwright | só nos E2E | `tests/e2e/` |
| Ruff | `pyproject.toml` | Lint |
| Black | `pyproject.toml` | Formatação, linha 100 |
| mypy | `pyproject.toml` | Tipos em `src`, `strict = true` com `allow_untyped_defs` |
| Bandit | `.bandit` | SAST |

## Persistência e formato

Arquivos: `.properties`, `.txt`, JSON, CSV, XLSX, logs texto. Sem banco de dados.

## Empacotamento

`pyproject.toml` não declara `[project]`, scripts de console nem dependências. A fonte de instalação é `resouces/requirements.txt`. Versões não estão pinadas (apenas mínimos).
