# Estrutura de código

## Organização

```
ExtratorNotasCorretagem/
  src/                 módulos da aplicação Python (scripts, sem pacote)
  src/validations/     scripts manuais de debug
  src/resouces/        mapeamento paralelo menor
  rust/src/            biblioteca Rust
  rust/src/bin/        sete binários Rust
  rust/assets/         páginas HTML embutidas nos binários
  rust/tests/          testes de integração Rust e teste JavaScript
  tests/               pytest
  tests/e2e/           Playwright
  scripts/             testes, SAST, mapeamento, branches
  resouces/            config, mapeamentos, entrada e saída (usados pelas duas versões)
  docs/                guias e prints
```

`src` entra no `sys.path` pelos testes (`tests/conftest.py`) e pela execução `python src/<script>.py`.

## Classificação dos arquivos de produção (Python)

| Arquivo | Classe | Responsabilidade |
| --- | --- | --- |
| `src/extratorNotasCorretagem.py` | Service + CLI | Extração, deduplicação, exportação, métricas |
| `src/orchestration.py` | Service | Workers, parciais, reducer |
| `src/processing_jobs.py` | Service | Estados dos jobs web, parada, ponto sem volta |
| `src/webapp.py` | Controller + UI | FastAPI, jobs, OCR, HTML embutido |
| `src/stats_webapp.py` | Controller + UI | Dashboard |
| `src/config.py` | Configuration | `application.properties` e mapeamento |
| `src/feature_flags.py` | Configuration | Precedência da orquestração |
| `src/execution_stats.py` | Repository | Leitura dos JSON de execução |
| `src/gerar_ticker_mapping.py` | Utility | Geração de mapeamento |
| `src/sanitize_tickers.py` | Utility | Validação B3 dos tickers |
| `src/collect_asset_descriptions.py` | Utility | Coleta de descrições nos PDFs |
| `src/review_unmapped_mappings.py` | Utility | Revisão manual de não mapeados |
| `resouces/*.properties` | Configuration | Senha, pastas, flag, de-para |
| `tests/*.py` | Test | Unidade e integração |
| `tests/e2e/*.py` | Test | E2E e prints |
| `src/validations/*` | Utility | Debug fora da suíte pytest |

## Classificação dos arquivos de produção (Rust)

| Arquivo | Classe | Responsabilidade |
| --- | --- | --- |
| `rust/src/web.rs` | Controller | Rotas, execução dos jobs, upload, download, reinício e encerramento |
| `rust/src/jobs.rs` | Service | Estados dos jobs, parada, ponto sem volta |
| `rust/src/dashboard.rs` | Controller | Rotas do dashboard |
| `rust/src/pages.rs`, `rust/assets/*.html` | UI | Páginas embutidas |
| `rust/src/pipeline.rs` | Service | Escolha do modo e laço sequencial |
| `rust/src/orchestration.rs` | Service | Threads, fila, parciais, redução |
| `rust/src/listing.rs` | Service | Lista de tarefas, ZIP, filtro de ano |
| `rust/src/pdf.rs`, `rust/src/extract.rs` | Service | Texto do PDF e operações |
| `rust/src/ticker.rs`, `rust/src/numbers.rs`, `rust/src/dedup.rs` | Service | Ticker, números, datas repetidas |
| `rust/src/export.rs` | Service | CSV, XLSX, JSON |
| `rust/src/stats.rs` | Repository | Gravação e leitura dos JSON de execução |
| `rust/src/ocr.rs`, `rust/src/dividends.rs` | Service | OCR e linhas de dividendos |
| `rust/src/config.rs`, `rust/src/flags.rs` | Configuration | `application.properties` e orquestração |
| `rust/src/model.rs` | Model | Operação e estruturas de execução |
| `rust/src/mapping_utils.rs` | Utility | Coleta, geração, sanitização e revisão de mapeamento |
| `rust/src/bin/*.rs` | CLI | Entrada de cada binário |
| `rust/tests/*` | Test | Integração e cópia tabulada |

## Onde está o código de interrupção

| Papel | Python | Rust |
| --- | --- | --- |
| Estados e sinal | `src/processing_jobs.py` | `rust/src/jobs.rs` |
| Rota | `src/webapp.py:3477` | `rust/src/web.rs:1078` |
| Execução e limpeza | `src/webapp.py:2914-3092` | `rust/src/web.rs:533-635` |
| Verificação sequencial | `src/extratorNotasCorretagem.py:1321` | `rust/src/pipeline.rs:141` |
| Verificação paralela | `src/orchestration.py:157`, 274 | `rust/src/orchestration.rs:128` |
| Reiniciar e Encerrar | `src/webapp.py:127-229` | `rust/src/web.rs:171-345` |
| Textos na página | `src/webapp.py:1222`, 1974, 2643 | `rust/assets/notes.html:710`, 1462, 2131 |

## Padrões

- Scripts com `if __name__ == "__main__"` e `argparse`.
- Funções de módulo; poucas classes (`ConfigManager`, `TickerMapper`, `TickerSanitizer`).
- Estado global: `config`, `logger`, `stop_processing`, `_PROCESS_JOBS`, `_JOB_MANAGER`, `_OCR_ENGINE`.
- Import tardio de `orchestration` e de RapidOCR para não acoplar o arranque.
- DataFrame pandas como contrato interno da extração de notas.
- Jobs web identificados por UUID hex; parciais JSON com índice de 4 dígitos.
- Parada cooperativa por funções `should_stop`/`begin_commit` em Python e `ReadControl` em Rust.
- Em Rust, estado HTTP em `AppState`, jobs tipados em `JobManager` e páginas incluídas com `include_str!`.

## Grafo de imports internos

- `extratorNotasCorretagem` → `config`
- `orchestration` → `feature_flags`, `config` (tardio), `extratorNotasCorretagem` (tardio)
- `webapp` → `processing_jobs`, `config`, `feature_flags`, `extratorNotasCorretagem`, `orchestration` (tardio)
- `stats_webapp` → `execution_stats`
- `execution_stats` → `config`
- `feature_flags` → `config` (tardio)
- `gerar_ticker_mapping` → `config`, `collect_asset_descriptions` (tardio)
- `collect_asset_descriptions` → `config`

Não há ciclo de import no carregamento: `orchestration` só importa o extrator dentro de `_extrator()`. As dependências entre os módulos Rust estão em `dependencies.md`.

## Arquivos grandes

- `src/webapp.py`: 3611 linhas (API + OCR + HTML).
- `src/extratorNotasCorretagem.py`: 1770 linhas.
- `rust/assets/notes.html`: 2215 linhas.
- `src/stats_webapp.py`: 698 linhas, a maior parte HTML.
- `rust/src/web.rs`: 1191 linhas.

Inventário de componentes: `component-inventory.md`. APIs: `api-documentation.md`.
