# Stack tecnológico

## Linguagem e runtime

| Item | Versão observada | Uso |
| --- | --- | --- |
| Python | 3.8+ (`target-version = py38` no Ruff/Black; README pede 3.8+) | Versão Python da aplicação |
| pip + venv | `.venv` local | Instalação Python |
| Rust | Edição 2021 (`rust/Cargo.toml`) | Versão Rust da aplicação |
| Cargo | Versão mínima não declarada | Build, dependências e testes Rust |
| Node.js | Versão não declarada | Só `rust/tests/notes_tsv.test.js` |

Não há `package.json` de aplicação, Docker nem manifests Kubernetes no código atual.

## Frameworks Python

| Nome | Restrição em `requirements.txt` | Uso |
| --- | --- | --- |
| FastAPI | `>=0.115.0` | `webapp.py`, `stats_webapp.py` |
| uvicorn | `>=0.30.0` | Servidor ASGI |
| python-multipart | `>=0.0.9` | Upload |

A UI é HTML/CSS/JS embutido nas strings `HTML_PAGE`, sem framework JavaScript.

## Bibliotecas de domínio Python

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

Stdlib relevante: `argparse`, `zipfile`, `logging`, `difflib`, `concurrent.futures`, `threading`, `subprocess`, `json`, `signal`.

## Bibliotecas Rust

Versões resolvidas em `rust/Cargo.lock`.

| Nome | Versão | Uso |
| --- | --- | --- |
| axum | 0.8.9 | Rotas HTTP e upload multipart |
| tokio | 1.55.0 | Runtime assíncrono |
| tower-http | 0.6.11 | Declarado, sem uso encontrado |
| clap | 4.6.10 | Argumentos de linha de comando |
| pdf-extract | 0.7.12 | Texto dos PDFs |
| lopdf | 0.34.0 | Estrutura do PDF |
| zip | 2.6.1 | Entradas ZIP |
| rust_xlsxwriter | 0.79.4 | XLSX |
| csv | 1.4.0 | CSV |
| serde_json | 1.0.157 | JSON |
| regex | 1.13.2 | Extração de texto |
| chrono | 0.4.46 | Datas |
| uuid | 1.29.3 | Identificadores |
| image | 0.25.10 | Imagem do extrato |
| reqwest | 0.12.28 | Declarado, sem uso encontrado; a busca web do mapeamento não foi portada (`docs/QUICKSTART.md`) |
| windows | 0.58.0 | OCR nativo, compilado só no Windows |

## OCR por sistema operacional

| Sistema | Python | Rust |
| --- | --- | --- |
| Windows | RapidOCR | Windows.Media.Ocr |
| Mac | RapidOCR | `rapidocr_core` |
| Linux | RapidOCR | `rapidocr_core` |

## Qualidade e testes

| Ferramenta | Config | Uso |
| --- | --- | --- |
| pytest | `pytest.ini`, `pyproject.toml` | Suíte em `tests/` |
| pytest-cov | `requirements.txt`, `pytest.ini` | Cobertura de `src` |
| Playwright | só nos E2E | `tests/e2e/` |
| cargo test | `rust/Cargo.toml` | `rust/tests/` e testes de `web.rs` |
| node --test | nenhuma | `rust/tests/notes_tsv.test.js` |
| Ruff | `pyproject.toml` | Lint |
| Black | `pyproject.toml` | Formatação, linha 100 |
| mypy | `pyproject.toml` | Tipos em `src`, `strict = true` com `allow_untyped_defs` |
| Bandit | `.bandit` | SAST |
| GitHub Actions | `.github/workflows/testes.yml` | Testes e qualidade em quatro sistemas |

## Persistência e formato

Arquivos: `.properties`, `.txt`, JSON, CSV, XLSX, logs texto. Sem banco de dados.

## Empacotamento

`pyproject.toml` não declara `[project]`, scripts de console nem dependências. A fonte de instalação Python é `resouces/requirements.txt`. As versões Python não estão pinadas (apenas mínimos). As versões Rust estão fixadas pelo `rust/Cargo.lock`.
