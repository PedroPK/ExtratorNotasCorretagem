# Documentação de APIs

Não há OpenAPI versionado além do gerado pelo FastAPI em tempo de execução; a versão Rust não gera nenhum. Autenticação: nenhuma. Rate limit: nenhum.

## CLI do extrator

Comando: `python src/extratorNotasCorretagem.py` ou, em `rust/`, `cargo run --bin extrator --`

| Argumento | Efeito |
| --- | --- |
| `--year` / `-y` | Processa só PDFs cujo nome contém o ano |
| `--ticker` / `-t` | Filtra o resultado após a extração |
| `--sort-by` / `-s` | `name` (padrão), `mtime` ou `ctime` |
| `--orchestration` / `--no-orchestration` | Liga ou desliga workers nesta execução |

Entrada: `input.folder`. Saída: `output.folder` no formato `output.format`.

Interrupção em Python: o primeiro Ctrl+C pede a parada e o segundo força a saída (`src/extratorNotasCorretagem.py:47-63`). No modo sequencial, a parada ocorre após o arquivo atual. No paralelo, os arquivos já enviados aos workers são lidos até o fim. Em Rust não há tratamento de Ctrl+C: o sistema encerra o processo.

## CLI da webapp

Comando: `python src/webapp.py` ou, em `rust/`, `cargo run --bin webapp --`

| Argumento | Padrão | Efeito |
| --- | --- | --- |
| `--host` | `0.0.0.0` | Bind |
| `--port` | `8010` em Python, `8000` em Rust | Porta |
| `--open-browser` / `--no-open-browser` | abre, salvo `WEBAPP_E2E_DEMO=1` | Navegador |
| `--browser-delay` | `1.0` | Atraso em segundos (só Python) |
| `--orchestration` / `--no-orchestration` | ambiente/config | Padrão da instância; a caixa da página ainda decide o job |

As duas versões sobem com encerramento e reinício habilitados quando iniciadas por estes comandos.

## CLI do dashboard

Comando: `python src/stats_webapp.py` ou, em `rust/`, `cargo run --bin stats_webapp --`. Argumentos: `--host` padrão `127.0.0.1`, `--port` padrão `8011`, `--no-open-browser`.

## HTTP da webapp (`src/webapp.py` e `rust/src/web.rs`)

As rotas são as mesmas nas duas versões (Rust: `rust/src/web.rs:50-63`).

| Método | Caminho | Entrada | Saída |
| --- | --- | --- | --- |
| GET | `/` | — | HTML das duas abas |
| POST | `/api/process-image` | multipart `file` (imagem), `payment_date` opcional | JSON com linhas de dividendo e `sheets_text` |
| POST | `/api/process` | PDFs/ZIPs, `year`, `ticker`, `sort_by`, `output_format`, `orchestration` | JSON síncrono do processamento |
| POST | `/api/process/start` | mesmos campos de notas | `{job_id, total_files}` |
| GET | `/api/process/input` | — | pasta, existência, total de PDFs |
| POST | `/api/process/input/start` | `year`, `ticker`, `sort_by`, `output_format`, `orchestration` | `{job_id, total_files}` |
| GET | `/api/process/status/{job_id}` | — | status, progresso, ETA, `result` |
| GET | `/api/process/current` | — | job mais recente, `app_action`, `app_action_error` |
| POST | `/api/process-image/start` | como `/api/process-image` | `{job_id, total_files}` |
| POST | `/api/process/cancel/{job_id}` | — | `job_id`, `status`, `accepted`, `message` |
| GET | `/api/system/health` | — | `status`, `boot_id`, `orchestration_enabled` |
| POST | `/api/system/shutdown` | — | 403 se não for CLI; 409 se a outra ação estiver pendente; `shutting_down` e `interrupting_job` |
| POST | `/api/system/reboot` | — | 403; 409 idem; `rebooting`, `boot_id` e `interrupting_job` |
| GET | `/api/download/{filename}` | nome em `output.folder` | arquivo; 400 se o caminho sair da pasta |

Erros típicos: 400 (entrada inválida), 404 (job, pasta ou arquivo), 403/409 (sistema), 500 (falha de OCR ou exportação).

Um job por vez: um segundo início recebe 409 com `job_id`. Reiniciar e Encerrar esperam o job parar (o arquivo em leitura termina) antes de agir.

Modo demo: `WEBAPP_E2E_DEMO=1` devolve payload fixo para imagem e para upload `e2e_sample.pdf`; os nomes `e2e_interrupt.*` ficam em andamento até a parada ou por 10 s.

### Estados e textos de um job

| Estado | Mensagem (igual nas duas versões) |
| --- | --- |
| `cancelling` | "Aguarde. Terminando o arquivo em leitura..." |
| `cancelled` | "Processamento interrompido. Parciais descartados." ou "Interrompido. Não foi possível apagar: ..." |
| `failed` | "Falha durante o processamento." ou "Falha ao interromper o processamento." |

A página mostra "Interrompendo" durante `cancelling` e "Interrompido" em `cancelled`. `accepted: false` significa que a gravação já começou ou o job acabou.

## HTTP do dashboard (`src/stats_webapp.py` e `rust/src/dashboard.rs`)

| Método | Caminho | Entrada | Saída |
| --- | --- | --- | --- |
| GET | `/` | — | HTML |
| GET | `/api/history` | `limit` (1 a 200, padrão 20) | `{summary, runs}` |

## Contratos internos

### Operação exportável

`Data` (`DD/MM/YYYY`), `Ticker`, `Operação` (`C`/`V`), `Quantidade`, `Preço` (ponto decimal na memória).

Campos internos até a deduplicação: `_origem`, `_arquivo`, `_pagina`.

### Planilha exportada

`dados_extraidos{_TICKER}_{YYYYmmdd_HHMMSS}.{csv|xlsx|json}` em `output.folder`.

### Parcial de job

Arquivo `jobs/{job_id}/parts/{indice:04d}.json` com `index`, `file_name`, `origin`, `status`, `error`, `operations`.

### JSON de execução

`execucao_{execution_id}.json` com `started_at`, `status`, `implementation` (`python`/`rust`), `execution_mode` (`sequential`/`orchestrated`), `worker_count`, `totals` (`elapsed_seconds`, médias, `records_discarded_overlap`) e `files[]`. Em Rust, o modo paralelo não preenche `files` nem `pages_processed` (`rust/src/orchestration.rs:192-199`).

### Configuração

Chaves em `resouces/application.properties`: `pdf.password`, `logging.level`, `output.format`, `input.folder`, `output.folder`, `logs.folder`, `stats.folder`, `orchestration.enabled`, `orchestration.workers`, `orchestration.jobs.folder`.

## CLIs auxiliares

- `python src/gerar_ticker_mapping.py [--from-pdf] [--year] [--output]`
- `python src/sanitize_tickers.py [--fix] [--report]`
- `python src/collect_asset_descriptions.py`
- `python src/review_unmapped_mappings.py`

Em Rust, os binários têm os mesmos nomes. `sanitize_tickers` aceita `--fix` e `--report`, mas `--fix` só mostra a correção, sem gravar (`rust/src/mapping_utils.rs`). Os demais não aceitam argumentos.
