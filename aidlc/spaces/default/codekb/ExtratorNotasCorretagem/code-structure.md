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
| `rust/src/web.rs` | Controller | Rotas, jobs, upload, download, encerramento |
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
| Rota de cancelamento | `src/webapp.py:2704-2733` | `rust/src/web.rs:501-514` |
| Execução do job | `src/webapp.py:2333-2428` | `rust/src/web.rs:315-379` |
| Verificação sequencial | `src/extratorNotasCorretagem.py:1270-1282` | `rust/src/pipeline.rs:60` |
| Verificação paralela | `src/orchestration.py:151-160`, 258-264 | `rust/src/orchestration.rs:117` |
| Encerrar e reiniciar | `src/webapp.py:64-161`, 2747-2776 | `rust/src/web.rs:107-129` |
| Botões de sistema na página | `src/webapp.py:1493-1530`, 2041-2075 | mesma lógica em `rust/assets/notes.html` |
| Envio e consulta de notas | `src/webapp.py:1918-1936`, 2090-2140 | mesma lógica em `rust/assets/notes.html` |

Em `rust/assets/notes.html`, o número da linha é o de `src/webapp.py` menos 442. O comportamento está em `architecture.md`.

## Padrões

- Scripts com `if __name__ == "__main__"` e `argparse`.
- Funções de módulo; poucas classes (`ConfigManager`, `TickerMapper`, `TickerSanitizer`).
- Estado global: `config`, `logger`, `stop_processing`, `_PROCESS_JOBS`, `_OCR_ENGINE`.
- Import tardio de `orchestration` e de RapidOCR para não acoplar o arranque.
- DataFrame pandas como contrato interno da extração de notas.
- Jobs web identificados por UUID hex; parciais JSON com índice de 4 dígitos.
- Parada cooperativa em Python por função `should_stop`; em Rust por `Option<Arc<AtomicBool>>`.
- Em Rust, estado HTTP em `AppState`, jobs guardados como `serde_json::Value` e páginas incluídas com `include_str!`.

## Grafo de imports internos

- `extratorNotasCorretagem` → `config`
- `orchestration` → `feature_flags`, `config` (tardio), `extratorNotasCorretagem` (tardio)
- `webapp` → `config`, `feature_flags`, `extratorNotasCorretagem`, `orchestration` (tardio)
- `stats_webapp` → `execution_stats`
- `execution_stats` → `config`
- `feature_flags` → `config` (tardio)
- `gerar_ticker_mapping` → `config`, `collect_asset_descriptions` (tardio)
- `collect_asset_descriptions` → `config`

Não há ciclo de import no carregamento: `orchestration` só importa o extrator dentro de `_extrator()`. As dependências entre os módulos Rust estão em `dependencies.md`.

## Arquivos grandes

- `src/webapp.py`: 2848 linhas (API + OCR + HTML).
- `src/extratorNotasCorretagem.py`: 1710 linhas.
- `rust/assets/notes.html`: 1708 linhas.
- `src/stats_webapp.py`: 698 linhas, a maior parte HTML.
- `rust/src/web.rs`: 540 linhas.

Inventário de componentes: `component-inventory.md`. APIs: `api-documentation.md`.
