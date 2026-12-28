# Dependências

## Externas Python (runtime)

Fonte: `resouces/requirements.txt`. Sem lockfile.

| Pacote | Quem usa |
| --- | --- |
| pdfplumber | `processar_pdf`, coleta de descrições, `scripts/run_map_from_pdfs.py` |
| pandas | extrator, webapp, testes |
| openpyxl | exportação XLSX |
| tqdm | declarado; uso direto não visto no núcleo lido |
| requests | `gerar_ticker_mapping.TickerMapper.search_b3_api` |
| fastapi | `webapp`, `stats_webapp` |
| uvicorn | arranque das duas apps web |
| python-multipart | uploads FastAPI |
| httpx | testes da web |
| pillow | OCR |
| rapidocr | `_get_ocr_engine` |
| onnxruntime | backend do RapidOCR |
| pytest | suíte |
| pytest-cov | cobertura |

Playwright é importado em `tests/e2e/` e não aparece em `requirements.txt`. A opção `timeout` de `pytest.ini` depende de `pytest-timeout`, que também não aparece.

Ruff, Black, mypy e Bandit são ferramentas de desenvolvimento citadas no README e nos scripts SAST; não estão em `requirements.txt`.

## Externas Rust

Fonte: `rust/Cargo.toml`, com `rust/Cargo.lock` versionado. As versões estão em `technology-stack.md`.

| Pacote | Quem usa |
| --- | --- |
| axum, tokio | `web.rs`, `dashboard.rs`, binários web |
| clap | `extrator`, `webapp`, `stats_webapp`, `sanitize_tickers` |
| lopdf, pdf-extract | `pdf.rs` |
| zip | `listing.rs` |
| rust_xlsxwriter, csv | `export.rs` |
| regex | extração, tickers, dividendos, mapeamento |
| serde, serde_json | modelos, jobs, estatísticas |
| uuid, chrono | identificadores, datas |
| image | `ocr.rs` |
| rapidocr-core (local, fora do Windows) | `ocr.rs` |
| sha2, tar, flate2 | declarados para o preparo do OCR (**inferência**) |
| windows (só no Windows) | `ocr.rs` |
| tempfile, tower, http-body-util | testes |
| tower-http, reqwest, thiserror, anyhow | declarados; nenhum uso encontrado em `rust/src` |

## Externas (serviço)

- Modelo RapidOCR em português, baixado na primeira leitura (README). Só a versão Python.
- Consulta HTTP opcional na geração de tickers (`search_b3_api`); o TODO no código indica integração incompleta. Não foi portada para Rust.
- Navegador do usuário para a UI local.
- Pacote de idioma do OCR do Windows, para a versão Rust (**inferência**).

Não há Redis, banco nem fila externa no código em execução.

## Internas Python

```
webapp.py
  -> processing_jobs
  -> config, feature_flags, extratorNotasCorretagem
  -> orchestration (se a flag do job estiver ligada)

stats_webapp.py
  -> execution_stats -> config

extratorNotasCorretagem.py
  -> config
  -> orchestration (somente no __main__ se a flag estiver ligada)

orchestration.py
  -> feature_flags
  -> config (tardio)
  -> extratorNotasCorretagem (tardio)

feature_flags.py
  -> config (tardio)

gerar_ticker_mapping.py
  -> config
  -> collect_asset_descriptions (se --from-pdf)

collect_asset_descriptions.py
  -> config

scripts/run_map_from_pdfs.py
  -> config, gerar_ticker_mapping
```

## Internas Rust

```
bin/webapp.rs -> web
bin/extrator.rs -> config, flags, pipeline, export, ticker
bin/stats_webapp.rs -> dashboard
demais binários -> mapping_utils

web -> jobs, config, flags, listing, pipeline, export, dedup, ocr, pages
dashboard -> config, pages, stats
pages -> config, flags
pipeline -> config, listing, extract, dedup, stats, orchestration
orchestration -> config, flags, listing, extract, dedup, stats
extract -> config, pdf, numbers, ticker, stats
export -> config, dedup, ticker
ocr -> dividends -> numbers
ocr -> ocr_assets
stats, flags -> config
mapping_utils -> config, listing, pdf
```

## Dependência entre as versões

O código Python e o código Rust não se chamam. Eles compartilham:

- a configuração, os mapeamentos e as pastas de `resouces/`, inclusive a de saída;
- o formato dos arquivos de estatística, lido pelos dois dashboards;
- a página de notas, mantida em duas cópias.

## Arquivos de dados de que o código depende

| Arquivo | Consumidor |
| --- | --- |
| `resouces/application.properties` | `config.get_config`, `rust/src/config.rs` |
| `resouces/tickerMapping.properties` | `ConfigManager.get_ticker_mapping`, `rust/src/config.rs` |
| `resouces/tickerMapping_options.properties` | `TickerMapper` |
| `resouces/inputNotasCorretagem/` | CLI e job da pasta de entrada |
| `resouces/output/` | exportação e download |
| `resouces/output/stats/` | dashboard |
| `resouces/output/jobs/` | orquestração |
| `src/resouces/tickerMapping.properties` | cópia menor; o extrator lê `resouces/` na raiz |

## Ordem de resolução da flag

A ordem é a mesma nas duas versões.

1. Argumento explícito da execução ou campo `orchestration` do job web.
2. `EXTRATOR_ORQUESTRATION`.
3. `orchestration.enabled`.
4. `false`.
