# Dependências

## Externas (runtime)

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

Playwright é importado em `tests/e2e/` e não aparece em `requirements.txt`.

Ruff, Black, mypy e Bandit são ferramentas de desenvolvimento citadas no README e nos scripts SAST; não estão em `requirements.txt`.

## Externas (serviço)

- Modelo RapidOCR em português, baixado na primeira leitura (README).
- Consulta HTTP opcional na geração de tickers (`search_b3_api`); o TODO no código indica integração incompleta.
- Navegador do usuário para a UI local.

Não há Redis, banco nem fila externa no código em execução.

## Internas

```
webapp.py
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

## Arquivos de dados de que o código depende

| Arquivo | Consumidor |
| --- | --- |
| `resouces/application.properties` | `config.get_config` |
| `resouces/tickerMapping.properties` | `ConfigManager.get_ticker_mapping` |
| `resouces/tickerMapping_options.properties` | `TickerMapper` |
| `resouces/inputNotasCorretagem/` | CLI e job da pasta de entrada |
| `resouces/output/` | exportação e download |
| `resouces/output/stats/` | dashboard |
| `resouces/output/jobs/` | orquestração |
| `src/resouces/tickerMapping.properties` | cópia menor; o extrator lê `resouces/` na raiz |

## Ordem de resolução da flag

1. Argumento explícito da execução ou campo `orchestration` do job web.
2. `EXTRATOR_ORQUESTRATION`.
3. `orchestration.enabled`.
4. `false`.
