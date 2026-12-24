# Developer Code Scan

## Developer Code Scan Results

### Scan Coverage
- **Analyzed deeply**:
  - `src/extratorNotasCorretagem.py`
  - `src/orchestration.py`
  - `src/webapp.py`
  - `src/stats_webapp.py`
  - `src/config.py`
  - `src/feature_flags.py`
  - `src/execution_stats.py`
  - `src/gerar_ticker_mapping.py`
  - `src/sanitize_tickers.py`
  - `src/collect_asset_descriptions.py`
  - `src/review_unmapped_mappings.py`
  - `src/resouces/`
  - `src/validations/`
  - `tests/`
  - `scripts/`
  - `resouces/application.properties`
  - `resouces/requirements.txt`
  - `resouces/tickerMapping.properties`
  - `resouces/tickerMapping_options.properties`
  - `resouces/all_descriptions_clean.txt`
  - `docs/`
  - `README.md`
  - `CHANGELOG.md`
  - `pyproject.toml`
  - `pytest.ini`
  - `.bandit`
  - `.gitignore` (bloco do projeto)
  - `AGENTS.md` (seção do projeto)
- **Skimmed only**:
  - `docs/img/` (prints da interface; conteúdo visual, sem código)
  - `src/validations/*.py` de debug (inventário lido; lógica interna só amostrada)
  - `CHANGELOG.md` e `docs/RELEASE_NOTES.md` (histórico; versões recentes lidas)
- **Left out**:
  - `.venv/`
  - `__pycache__/`
  - `.pytest_cache/`
  - `.mypy_cache/`
  - `tmp/`
  - `resouces/output/`
  - `resouces/inputNotasCorretagem/` (PDFs, ZIP e imagens ignorados pelo git)
  - `tests/e2e/fixtures/` (PDF e PNG de fixture)
  - `*.pyc`

### Packages Found
- ExtratorNotasCorretagem — aplicação monolítica — Python — extração de notas de corretagem B3, OCR de dividendos, CLI, web e dashboard
- `src` — módulos soltos (sem `src/__init__.py`) — Python — núcleo, web e utilitários
- `tests` — suíte pytest — Python — unidade, integração e E2E
- `src/validations` — scripts de debug — Python — inspeção manual de PDFs e mapeamentos
- `scripts` — helpers — Python/shell/PowerShell — testes, SAST, geração de mapeamento e fluxo de branches

### Build System
- **Type**: pip + `pyproject.toml` (somente configuração de ferramentas; sem `[project]` nem lockfile)
- **Config Files**: `pyproject.toml`, `pytest.ini`, `resouces/requirements.txt`, `.bandit`
- **Build Dependencies**: `src` depende de `resouces/` (config e mapeamentos); `tests` injeta `src` no `sys.path`; `webapp.py` e `orchestration.py` importam `extratorNotasCorretagem`

### APIs Discovered
- CLI — `src/extratorNotasCorretagem.py` — `--year`/`-y`, `--ticker`/`-t`, `--sort-by`/`-s`, `--orchestration`/`--no-orchestration`
- CLI — `src/webapp.py` — `--host`, `--port`, `--open-browser`, `--no-open-browser`, `--browser-delay`, `--orchestration`
- CLI — `src/stats_webapp.py` — `--host`, `--port`, `--no-open-browser`
- CLI — `src/gerar_ticker_mapping.py` — `--from-pdf`, `--year`/`-y`, `--output`/`-o`
- CLI — `src/sanitize_tickers.py` — `--fix`, `--report`
- HTTP FastAPI — `src/webapp.py` — 12 rotas (`/`, `/api/process-image`, `/api/process`, `/api/process/start`, `/api/process/input`, `/api/process/input/start`, `/api/process/status/{job_id}`, `/api/process/cancel/{job_id}`, `/api/system/health`, `/api/system/shutdown`, `/api/system/reboot`, `/api/download/{filename}`)
- HTTP FastAPI — `src/stats_webapp.py` — 2 rotas (`/`, `/api/history`)
- Funções internas — `src/extratorNotasCorretagem.py` — `processar_pdf`, `montar_tarefas`, `analisar_pasta_ou_zip`, `deduplicar_operacoes_sobrepostas`, `exportar_dados`

### Frameworks & Libraries
- Python — 3.8+ (`pyproject.toml` `target-version = "py38"`) — runtime
- FastAPI — `>=0.115.0` — HTTP da webapp e do dashboard
- uvicorn — `>=0.30.0` — servidor ASGI
- pdfplumber — `>=0.10.3` — leitura de PDF
- pandas — `>=2.0.0` — DataFrame e exportação
- openpyxl — `>=3.0.0` — XLSX
- tqdm — `>=4.65.0` — progresso (declarado; o núcleo usa barra própria)
- requests — `>=2.25.1` — consulta de ticker em `gerar_ticker_mapping.py`
- python-multipart — `>=0.0.9` — upload multipart
- httpx — `>=0.27.0` — cliente HTTP de testes
- pillow — `>=10.0.0` — imagens do OCR
- rapidocr — `>=3.0.0` — OCR do extrato
- onnxruntime — `>=1.17.0` — runtime do modelo OCR
- pytest / pytest-cov — `>=7.0.0` / `>=4.0.0` — testes
- Playwright — usado em `tests/e2e/` — E2E (não está em `requirements.txt`)

### Test Coverage
- **Test Directories**: `tests/`, `tests/e2e/`
- **Test Frameworks**: pytest; Playwright nos E2E
- **Coverage Config**: presente em `pytest.ini` (`[coverage:run] source = src`)

### Code Quality Indicators
- **Linting**: Ruff, Black e mypy em `pyproject.toml`; Bandit em `.bandit`; SAST em `scripts/analyze_sast.py` e `scripts/run_sast.sh`
- **CI/CD**: nenhum pipeline em `.github/` (pasta ausente)
- **Documentation**: `README.md`, `docs/QUICKSTART.md`, `docs/TESTING.md`, `docs/ARQUITETURA_ORQUESTRACAO.md`, `docs/ANALISE_ESTRUTURA_PDFS.md`; docstrings nos módulos principais; números de testes no README/TESTING desatualizados

### Technical Debt Signals
- `src/webapp.py` (~2849 linhas) e `src/extratorNotasCorretagem.py` (~1710 linhas) concentram UI, HTTP, OCR e extração
- HTML/CSS/JS embutidos em `webapp.py` e `stats_webapp.py`
- Pasta `resouces/` com grafia divergente de “resources”
- `pdf.password` gravado em `resouces/application.properties`
- `logs.folder` duplicado em `application.properties` (a segunda linha, relativa, prevalece)
- `src/resouces/tickerMapping.properties` é um mapeamento paralelo menor, distinto de `resouces/tickerMapping.properties`
- `except:` nu em `processar_pdf` ao reabrir PDF com senha
- `gerar_ticker_mapping.py` linha 197: `TODO` de integração com APIs da B3
- `docs/QUICKSTART.md` passo de instalação contém o texto solto `ahh` no lugar do comando pip
- `README.md` cita `python3 analyze_sast.py` na raiz; o script está em `scripts/analyze_sast.py`
- Playwright ausente de `requirements.txt`
- Sem CI
- Itens abertos em `docs/ToDos.txt`: 3, 4, 5, 11, 13, 14, 15, 21, 24, 25
- Redis/Kubernetes descritos em `docs/ARQUITETURA_ORQUESTRACAO.md` ainda não implementados; o paralelo atual é `ThreadPoolExecutor` local

## Handoff Summary
- **Intent-relevant finding**: o comportamento a preservar no porte Rust está no pipeline `montar_tarefas` → `processar_pdf` → `deduplicar_operacoes_sobrepostas` → filtro de ticker → `exportar_dados`, com o caminho paralelo em `analisar_pasta_orquestrada` reusando as mesmas funções. Evidência: `src/extratorNotasCorretagem.py` (`processar_pdf` L772, `deduplicar_operacoes_sobrepostas` L696, CLI L1606) e `src/orchestration.py` (`reduzir_parciais` L30, `analisar_pasta_orquestrada` L130). As métricas já gravadas em `resouces/output/stats/execucao_*.json` (`elapsed_seconds`, médias por PDF/página/registro, `execution_mode`, `worker_count`) são a base de comparação de desempenho.
- **Risks / follow-up**: a extração depende de heurísticas de tabela de 11 colunas, fallback de texto `1-BOVESPA` e matching fuzzy em 6 estágios; o porte precisa reproduzir esses estágios e a regra de data repetida. A senha de PDF e o bind `0.0.0.0:8000` são fatos de segurança do sistema atual. `docs/ToDos.txt` item 24 é exatamente esta conversão Rust. Redis/K8s do plano de orquestração ficam fora do comportamento atual.
