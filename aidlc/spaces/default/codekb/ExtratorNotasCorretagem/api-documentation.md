# Documentação de APIs

Não há OpenAPI versionado além do gerado pelo FastAPI em tempo de execução. Autenticação: nenhuma. Rate limit: nenhum.

## CLI do extrator

Comando: `python src/extratorNotasCorretagem.py`

| Argumento | Efeito |
| --- | --- |
| `--year` / `-y` | Processa só PDFs cujo nome contém o ano |
| `--ticker` / `-t` | Filtra o DataFrame após a extração |
| `--sort-by` / `-s` | `name` (padrão), `mtime` ou `ctime` |
| `--orchestration` / `--no-orchestration` | Liga ou desliga workers nesta execução |

Entrada: `input.folder`. Saída: `output.folder` no formato `output.format`. Interrupção: primeiro Ctrl+C termina o arquivo atual; o segundo força a saída.

## CLI da webapp

Comando: `python src/webapp.py`

| Argumento | Padrão | Efeito |
| --- | --- | --- |
| `--host` | `0.0.0.0` | Bind |
| `--port` | `8000` | Porta |
| `--open-browser` / `--no-open-browser` | abre, salvo `WEBAPP_E2E_DEMO=1` | Navegador |
| `--browser-delay` | `1.0` | Atraso em segundos |
| `--orchestration` / `--no-orchestration` | ambiente/config | Padrão da instância; a caixa da página ainda decide o job |

Sobe com `app.state.allow_shutdown = True`.

## CLI do dashboard

Comando: `python src/stats_webapp.py` — `--host` padrão `127.0.0.1`, `--port` padrão `8011`, `--no-open-browser`.

## HTTP da webapp (`src/webapp.py`)

| Método | Caminho | Entrada | Saída |
| --- | --- | --- | --- |
| GET | `/` | — | HTML das duas abas |
| POST | `/api/process-image` | multipart `file` (imagem), `payment_date` opcional | JSON com linhas de dividendo e `sheets_text` |
| POST | `/api/process` | PDFs/ZIPs, `year`, `ticker`, `sort_by`, `output_format`, `orchestration` | JSON síncrono do processamento |
| POST | `/api/process/start` | mesmos campos de notas | `{job_id, total_files}` |
| GET | `/api/process/input` | — | pasta, existência, total de PDFs |
| POST | `/api/process/input/start` | `year`, `ticker`, `sort_by`, `output_format`, `orchestration` | `{job_id, total_files}` |
| GET | `/api/process/status/{job_id}` | — | status, progresso, ETA, `result` |
| POST | `/api/process/cancel/{job_id}` | — | `cancelling` ou estado final |
| GET | `/api/system/health` | — | `status`, `boot_id`, `orchestration_enabled` |
| POST | `/api/system/shutdown` | — | 403 se não for CLI; senão `shutting_down` |
| POST | `/api/system/reboot` | — | 403 se não for CLI; 409 se houver job ativo |
| GET | `/api/download/{filename}` | nome em `output.folder` | arquivo; 400 se o caminho sair da pasta |

Erros típicos: 400 (entrada inválida), 404 (job, pasta ou arquivo), 403/409 (sistema), 500 (falha de OCR ou exportação).

Modo demo: `WEBAPP_E2E_DEMO=1` devolve payload fixo para imagem e para upload `e2e_sample.pdf`.

## HTTP do dashboard (`src/stats_webapp.py`)

| Método | Caminho | Entrada | Saída |
| --- | --- | --- | --- |
| GET | `/` | — | HTML |
| GET | `/api/history` | `limit` (1 a 200, padrão 20) | `{summary, runs}` |

## Contratos internos

### Operação exportável

`Data` (`DD/MM/YYYY`), `Ticker`, `Operação` (`C`/`V`), `Quantidade`, `Preço` (ponto decimal na memória).

Campos internos até a deduplicação: `_origem`, `_arquivo`, `_pagina`.

### Parcial de job

Arquivo `jobs/{job_id}/parts/{indice:04d}.json` com `index`, `file_name`, `origin`, `status`, `error`, `operations`.

### JSON de execução

`execucao_{execution_id}.json` com `started_at`, `status`, `execution_mode` (`sequential`/`orchestrated`), `worker_count`, `totals` (`elapsed_seconds`, médias, `records_discarded_overlap`) e `files[]`.

### Configuração

Chaves em `resouces/application.properties`: `pdf.password`, `logging.level`, `output.format`, `input.folder`, `output.folder`, `logs.folder`, `stats.folder`, `orchestration.enabled`, `orchestration.workers`, `orchestration.jobs.folder`.

## CLIs auxiliares

- `python src/gerar_ticker_mapping.py [--from-pdf] [--year] [--output]`
- `python src/sanitize_tickers.py [--fix] [--report]`
- `python src/collect_asset_descriptions.py`
- `python src/review_unmapped_mappings.py`
