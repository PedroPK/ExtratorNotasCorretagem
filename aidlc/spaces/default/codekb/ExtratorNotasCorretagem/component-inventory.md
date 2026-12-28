# Inventário de componentes

Cada nome abaixo é o identificador usado no Scope of Analysis.

## Extrator CLI

- **Arquivos**: `src/extratorNotasCorretagem.py` (bloco `__main__`)
- **Responsabilidade**: ler argumentos, escolher sequencial ou orquestrado, filtrar ticker, exportar
- **Depende de**: Configuração, Feature flags, Processamento de PDF, Orquestração paralela, Exportação de dados

## Processamento de PDF

- **Arquivos**: `src/extratorNotasCorretagem.py` (`processar_pdf`, `montar_tarefas`, `analisar_pasta_ou_zip`, helpers de tabela e texto)
- **Responsabilidade**: abrir PDF/ZIP, extrair data e operações, fallback `1-BOVESPA`, métricas por arquivo e página; verificar o pedido de parada entre arquivos
- **Depende de**: Configuração, Mapeamento de tickers, pdfplumber, pandas

## Mapeamento de tickers

- **Arquivos**: `src/extratorNotasCorretagem.py` (`_extract_ticker_from_cells` e fuzzy), `resouces/tickerMapping.properties`, `DE_PARA_TICKERS`
- **Responsabilidade**: converter nome do ativo em ticker B3 em seis estágios
- **Depende de**: Configuração, `difflib`

## Deduplicação de datas

- **Arquivos**: `src/extratorNotasCorretagem.py` (`deduplicar_operacoes_sobrepostas`)
- **Responsabilidade**: uma versão por data entre arquivos; preservar continuação de página
- **Depende de**: campos `_origem`, `_arquivo`, `_pagina`

## Orquestração paralela

- **Arquivos**: `src/orchestration.py`
- **Responsabilidade**: ThreadPool, parciais JSON, lock do reducer, chamada da deduplicação; verificar o pedido de parada antes de entregar cada arquivo a um worker livre
- **Depende de**: Processamento de PDF, Feature flags, Configuração

## Exportação de dados

- **Arquivos**: `src/extratorNotasCorretagem.py` (`ordenar_dados_por_data`, `criar_aba_arvore`, `exportar_dados`)
- **Responsabilidade**: CSV, XLSX com abas Dados e Árvore, JSON
- **Depende de**: pandas, openpyxl, Configuração

## Configuração

- **Arquivos**: `src/config.py`, `resouces/application.properties`
- **Responsabilidade**: carregar properties, resolver caminhos a partir da raiz, ler mapeamento
- **Depende de**: sistema de arquivos

## Feature flags

- **Arquivos**: `src/feature_flags.py`
- **Responsabilidade**: `orchestration_enabled` e `orchestration_workers`
- **Depende de**: Configuração, variável `EXTRATOR_ORQUESTRATION`

## Estatísticas de execução

- **Arquivos**: `src/execution_stats.py`; escrita em `extratorNotasCorretagem._write_execution_stats`
- **Responsabilidade**: gravar e agregar `execucao_*.json`
- **Depende de**: Configuração

## Webapp de notas e dividendos

- **Arquivos**: `src/webapp.py`, `src/processing_jobs.py`
- **Responsabilidade**: UI, um job por vez, interrupção entre arquivos, upload, OCR RapidOCR, download, reinício e encerramento
- **Depende de**: Processamento de PDF, Orquestração paralela, Exportação de dados, Feature flags, FastAPI, Pillow, rapidocr

## Dashboard de estatísticas

- **Arquivos**: `src/stats_webapp.py`
- **Responsabilidade**: HTML e `GET /api/history`
- **Depende de**: Estatísticas de execução, FastAPI

## Utilitários de mapeamento

- **Arquivos**: `src/gerar_ticker_mapping.py`, `src/sanitize_tickers.py`, `src/collect_asset_descriptions.py`, `src/review_unmapped_mappings.py`, `scripts/run_map_from_pdfs.py`
- **Responsabilidade**: coletar descrições, gerar, sanitizar e revisar o de-para
- **Depende de**: Configuração, pdfplumber, requests

## Suite de testes

- **Arquivos**: `tests/`, `tests/e2e/`, `tests/conftest.py`, `pytest.ini`
- **Responsabilidade**: regressão do extrator, web, orquestração, mapeamento e E2E
- **Depende de**: pytest, httpx, Playwright (E2E)

## Scripts e validações

- **Arquivos**: `scripts/`, `src/validations/`
- **Responsabilidade**: SAST, pytest com cobertura, geração de mapeamento, debug de PDF
- **Depende de**: ambiente Python do projeto

## CLI Rust

- **Arquivos**: `rust/src/bin/extrator.rs`
- **Responsabilidade**: mesmos argumentos da CLI Python; processar, filtrar e exportar
- **Depende de**: Configuração e flags Rust, Núcleo Rust de extração, Exportação e estatísticas Rust

## Núcleo Rust de extração

- **Arquivos**: `rust/src/pipeline.rs`, `rust/src/listing.rs`, `rust/src/pdf.rs`, `rust/src/extract.rs`, `rust/src/ticker.rs`, `rust/src/numbers.rs`, `rust/src/dedup.rs`, `rust/src/model.rs`
- **Responsabilidade**: listar tarefas, ler texto de PDF, extrair operações, resolver ticker, deduplicar datas; laço sequencial
- **Depende de**: Configuração e flags Rust, Orquestração Rust, Exportação e estatísticas Rust, pdf-extract, lopdf, zip, regex

## Orquestração Rust

- **Arquivos**: `rust/src/orchestration.rs`
- **Responsabilidade**: threads sobre fila compartilhada, progresso por worker, parciais JSON, redução
- **Depende de**: Núcleo Rust de extração, Configuração e flags Rust, Exportação e estatísticas Rust

## Configuração e flags Rust

- **Arquivos**: `rust/src/config.rs`, `rust/src/flags.rs`
- **Responsabilidade**: ler `resouces/application.properties` e o mapeamento; decidir modo e número de workers
- **Depende de**: sistema de arquivos, variável `EXTRATOR_ORQUESTRATION`

## Exportação e estatísticas Rust

- **Arquivos**: `rust/src/export.rs`, `rust/src/stats.rs`
- **Responsabilidade**: gravar CSV, XLSX e JSON; gravar e agregar `execucao_*.json`
- **Depende de**: Configuração e flags Rust, rust_xlsxwriter, csv, serde_json

## Webapp Rust

- **Arquivos**: `rust/src/web.rs`, `rust/src/jobs.rs`, `rust/src/pages.rs`, `rust/src/bin/webapp.rs`, `rust/assets/notes.html`
- **Responsabilidade**: mesmas rotas e página da webapp Python; um job por vez, interrupção entre arquivos, upload, download, reinício e encerramento
- **Depende de**: Núcleo Rust de extração, Exportação e estatísticas Rust, OCR e dividendos Rust, Configuração e flags Rust, axum, tokio

## OCR e dividendos Rust

- **Arquivos**: `rust/src/ocr.rs`, `rust/src/ocr_assets.rs`, `rust/src/dividends.rs`, `rust/src/bin/preparar_ocr.rs`
- **Responsabilidade**: ler imagem (OCR do Windows; `rapidocr_core` no Mac e no Linux) e montar linhas de dividendos
- **Depende de**: `windows` (Windows), `rapidocr_core` (demais), Núcleo Rust de extração (`numbers.rs`)

## Dashboard Rust

- **Arquivos**: `rust/src/dashboard.rs`, `rust/src/bin/stats_webapp.rs`, `rust/assets/dashboard.html`
- **Responsabilidade**: HTML e `GET /api/history`
- **Depende de**: Exportação e estatísticas Rust, axum

## Utilitários de mapeamento Rust

- **Arquivos**: `rust/src/mapping_utils.rs`, `rust/src/bin/collect_asset_descriptions.rs`, `rust/src/bin/gerar_ticker_mapping.rs`, `rust/src/bin/sanitize_tickers.rs`, `rust/src/bin/review_unmapped_mappings.rs`
- **Responsabilidade**: coletar descrições, gerar, verificar e revisar o de-para
- **Depende de**: Núcleo Rust de extração, Configuração e flags Rust

## Suite de testes Rust

- **Arquivos**: `rust/tests/`, módulo de testes em `rust/src/web.rs`
- **Responsabilidade**: rotas, configuração, extração, exportação, estatísticas, progresso e cópia tabulada
- **Depende de**: cargo, tempfile, tower, http-body-util, Node.js (só `notes_tsv.test.js`)
