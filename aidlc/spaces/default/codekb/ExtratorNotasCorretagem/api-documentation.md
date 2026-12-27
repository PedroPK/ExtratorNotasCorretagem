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
| POST | `/api/process/cancel/{job_id}` | — | `cancelling` ou estado final |
| GET | `/api/system/health` | — | `status`, `boot_id`, `orchestration_enabled` |
| POST | `/api/system/shutdown` | — | 403 se não for CLI; senão `shutting_down` |
| POST | `/api/system/reboot` | — | 403 se não for CLI; 409 se houver job ativo; senão `rebooting` |
| GET | `/api/download/{filename}` | nome em `output.folder` | arquivo; 400 se o caminho sair da pasta |

Erros típicos: 400 (entrada inválida), 404 (job, pasta ou arquivo), 403/409 (sistema), 500 (falha de OCR ou exportação).

Não existe rota que liste jobs, nem rota que traga de volta um resultado sem conhecer o `job_id`.

Diferenças de efeito entre as versões:

- **Cancelar**: a resposta é igual, mas o efeito não. Veja "Alcance do cancelamento" em `architecture.md`.
- **Reiniciar**: em Rust, `rebooting` é devolvido sem reiniciar nada (`rust/src/web.rs:118-129`). Só a versão Rust recusa também jobs em `queued`.
- **Encerrar**: nenhuma das versões verifica jobs ativos.
- **Status**: em Rust, `elapsed_seconds` é sempre `0` e `eta_seconds` sempre `null`.

Modo demo: `WEBAPP_E2E_DEMO=1` devolve payload fixo para imagem e para upload `e2e_sample.pdf`.

### Estados e textos de um job

| Estado | Mensagem em Python | Mensagem em Rust |
| --- | --- | --- |
| `cancelling` | "Cancelamento solicitado. Finalizando arquivo atual..." | a mesma na resposta |
| `cancelled` | "Processamento interrompido pelo usuário." | "Processamento cancelado." (hoje não alcançada) |
| `failed` | "Falha durante o processamento." | "Falha no processamento." |

A página mostra "Cancelado" para o estado `cancelled`. Durante `cancelling`, continua mostrando "Processando" e "Em andamento" (`src/webapp.py:1928`). Ao recusar reinício ou encerramento, mostra "Ação bloqueada" e "Aguarde o processamento finalizar antes de reiniciar a aplicação." ou "... encerrar a aplicação.".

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
