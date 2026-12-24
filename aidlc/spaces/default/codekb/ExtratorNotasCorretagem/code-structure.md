# Estrutura de código

## Organização

```
ExtratorNotasCorretagem/
  src/                 módulos da aplicação (scripts, sem pacote)
  src/validations/     scripts manuais de debug
  src/resouces/        mapeamento paralelo menor
  tests/               pytest
  tests/e2e/           Playwright
  scripts/             testes, SAST, mapeamento, branches
  resouces/            config, mapeamentos, entrada e saída
  docs/                guias e prints
```

`src` entra no `sys.path` pelos testes (`tests/conftest.py`) e pela execução `python src/<script>.py`.

## Classificação dos arquivos de produção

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

## Padrões

- Scripts com `if __name__ == "__main__"` e `argparse`.
- Funções de módulo; poucas classes (`ConfigManager`, `TickerMapper`, `TickerSanitizer`).
- Estado global: `config`, `logger`, `stop_processing`, `_PROCESS_JOBS`, `_OCR_ENGINE`.
- Import tardio de `orchestration` e de RapidOCR para não acoplar o arranque.
- DataFrame pandas como contrato interno da extração de notas.
- Jobs web identificados por UUID hex; parciais JSON com índice de 4 dígitos.

## Grafo de imports internos

- `extratorNotasCorretagem` → `config`
- `orchestration` → `feature_flags`, `config` (tardio), `extratorNotasCorretagem` (tardio)
- `webapp` → `config`, `feature_flags`, `extratorNotasCorretagem`, `orchestration` (tardio)
- `stats_webapp` → `execution_stats`
- `execution_stats` → `config`
- `feature_flags` → `config` (tardio)
- `gerar_ticker_mapping` → `config`, `collect_asset_descriptions` (tardio)
- `collect_asset_descriptions` → `config`

Não há ciclo de import no carregamento: `orchestration` só importa o extrator dentro de `_extrator()`.

## Arquivos grandes

- `src/webapp.py`: cerca de 2849 linhas (API + OCR + HTML).
- `src/extratorNotasCorretagem.py`: cerca de 1710 linhas.
- `src/stats_webapp.py`: cerca de 699 linhas, a maior parte HTML.

Inventário de componentes: `component-inventory.md`. APIs: `api-documentation.md`.
