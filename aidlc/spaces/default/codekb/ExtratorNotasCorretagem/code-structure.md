# Estrutura do Código

## Organização

Módulos Python planos em `src/`, testes em `tests/`, utilitários em `scripts/`, documentação em `docs/` e recursos em `resouces/`. Não há package namespace formal em `src`.

## Módulos

| Caminho | Classificação | Responsabilidade |
|---|---|---|
| `src/extratorNotasCorretagem.py` | Service/use-case | Extração, filtros, reconciliador, estatísticas e exportação. |
| `src/config.py` | Configuration | `.properties`, resolução de caminhos e singleton. |
| `src/feature_flags.py` | Configuration | Precedência explícito/ambiente/configuração. |
| `src/orchestration.py` | Service | Threads, parciais, lock e reducer. |
| `src/webapp.py` | Controller/view | FastAPI, HTML/JS, OCR, jobs e download. |
| `src/stats_webapp.py` | Controller/dashboard | HTML e API de histórico. |
| `src/execution_stats.py` | Repository/aggregation | Lê e agrega JSON de execução. |
| `src/collect_asset_descriptions.py` | Utility | Descrições de ativos em PDFs/ZIP. |
| `src/gerar_ticker_mapping.py` | Utility/service | Gera mapeamentos e consulta fontes. |
| `src/sanitize_tickers.py` | Utility | Valida/corrige mapeamentos. |
| `src/review_unmapped_mappings.py` | Utility | Importa revisão manual. |
| `src/validations/` | Utility/debug | Diagnóstico ad hoc. |

## Testes

`tests/` contém unitários, integração HTTP e `tests/e2e/` contém Playwright. `conftest.py` configura importação Python. Arquivos cobrem core, exports, regex, sorting, logging, orquestração, mapeamentos, stats e web.

## Padrões

- Importações locais esperam `src` no `sys.path`.
- Configuração global lazy em `config.py`.
- Funções `_...` são interfaces internas.
- pandas é usado em processamento/exportação.
- FastAPI usa formulários, uploads e respostas HTML/JSON/File.
- Jobs usam dicionário, lock e threads daemon.
- HTML/CSS/JS são strings embutidas.

## Dependências internas

- `webapp -> extratorNotasCorretagem`, `config`, `feature_flags`, `orchestration`.
- `orchestration -> extratorNotasCorretagem`, `feature_flags`, `config`.
- `execution_stats -> config`.
- `stats_webapp -> execution_stats`.
- scripts ticker -> `config`, `collect_asset_descriptions`, `tickerMapping.properties`.
