## Developer Code Scan Results

### Scan Coverage
- **Análise profunda**:
  - `./` — rescan integral da raiz, seguindo `.gitignore` e excluindo exclusivamente conteúdo indicado abaixo.
  - `src/` — módulos principais, utilitários de mapeamento, orquestração, web, OCR, estatísticas e validações.
  - `tests/` — suítes unitárias, integração HTTP e E2E.
  - `scripts/` — utilitários SAST e geração de mapeamento.
  - `docs/` — documentação técnica e operacional relevante.
  - `resouces/` — configuração, requisitos e recursos não binários necessários à execução.
  - Arquivos raiz: `pyproject.toml`, `pytest.ini`, `README.md`, `CHANGELOG.md`, `.gitignore`.
- **Análise superficial**:
  - Imagens em `docs/img/` contabilizadas como documentação visual; não usadas como contrato.
  - `aidlc/` e `.aidlc/` excluídos como instalação/workflow AI-DLC.
  - `.github/agents/`, `.github/hooks/` e `.github/skills/` excluídos como extensão AI-DLC.
- **Excluídos**:
  - `.git/`, `.venv/`, `.mypy_cache/`, `.pytest_cache/`, `__pycache__/`, `build/`, `dist/`
  - PDFs, ZIPs, CSV/XLSX/JSON ignorados, `resouces/inputNotasCorretagem/` e `resouces/output/`
  - Logs, temporários, caches, ambientes e dados pessoais/exportações
  - Dependências e ambientes virtuais

### Packages Found
- `ExtratorNotasCorretagem` — aplicação — Python 3.8+ — extração de notas, dividendos e estatísticas.
- `src` — código-fonte — Python — núcleo, web, CLI, configuração, orquestração e mapeamento.
- `tests` — testes — Python/pytest/Playwright — unitários, integração, HTTP e navegador.
- `scripts` — utilitários — Python/bash — SAST e automação.
- `docs` — documentação — Markdown/imagens — operação, arquitetura, testes e releases.

### Build System
- **Type**: pip/venv; pytest; Ruff/Black/mypy; scripts shell/Python.
- **Config Files**: `pyproject.toml`, `pytest.ini`, `resouces/requirements.txt`, `.gitignore`.
- **Build Dependencies**: `src/` usa `resouces/application.properties`, `tickerMapping.properties` e diretórios locais.

### APIs Discovered
- FastAPI — `src/webapp.py` — 13 rotas HTTP.
- FastAPI — `src/stats_webapp.py` — HTML e `GET /api/history`.
- CLI — `src/extratorNotasCorretagem.py` — ano, ticker, ordenação e orquestração.
- CLIs auxiliares — coleta, geração, sanitização e revisão de mapeamentos.
- Nenhuma especificação OpenAPI YAML mantida no repositório; FastAPI gera runtime.

### Frameworks & Libraries
- FastAPI/Uvicorn, pandas, pdfplumber, OpenPyXL, Pillow, RapidOCR/ONNX Runtime, requests, httpx, pytest/pytest-cov, Playwright, Ruff, Black e mypy.

### Test Coverage
- **Test Directories**: `tests/`, incluindo `tests/e2e/`; `src/validations/` são scripts auxiliares.
- **Test Frameworks**: pytest; TestClient; Playwright síncrono.
- **Coverage Config**: pytest-cov configurável; sem resultado observado.

### Code Quality Indicators
- **Linting**: Ruff, Black e mypy em `pyproject.toml`.
- **CI/CD**: nenhum workflow encontrado em `.github/workflows`.
- **Documentation**: README e `docs/` extensos; plano de orquestração pode ser confundido com implementação.

### Technical Debt Signals
- `src/webapp.py` concentra servidor, apresentação, OCR e exportação em módulo muito grande.
- Jobs assíncronos são in-memory e dependem do processo.
- Redis/Kubernetes documentados não são implementação atual.
- README afirma 82 testes, mas isto não foi confirmado por execução.
- Sem lockfile exato e sem OpenAPI YAML versionado.
- Bind web amplo por padrão e gates locais de shutdown/reboot.

## Handoff Summary
- **Evidência mais relevante**: `pdfplumber` + pandas extraem, normalizam e reconciliam; `src/webapp.py` expõe 13 rotas; `src/stats_webapp.py` expõe histórico. Estado em memória e filesystem são os limites reais da arquitetura atual.
- **Riscos / follow-up**: preservar contratos de upload, job, erro, download e dashboard; não confundir Redis/Kubernetes planejados com componentes atuais.
- **Comparação com Git**: `4777c32` introduziu os documentos atuais e continha API anterior mais rica. Os detalhes foram revalidados no código e restaurados.
- **Limitação**: análise estática integral sem executar testes, builds, servidores ou programas.
