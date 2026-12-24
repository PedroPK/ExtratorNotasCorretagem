# Inventário de componentes

Cada nome abaixo é o identificador usado no Scope of Analysis.

## Extrator CLI

- **Arquivos**: `src/extratorNotasCorretagem.py` (bloco `__main__`)
- **Responsabilidade**: ler argumentos, escolher sequencial ou orquestrado, filtrar ticker, exportar
- **Depende de**: Configuração, Feature flags, Processamento de PDF, Orquestração paralela, Exportação de dados

## Processamento de PDF

- **Arquivos**: `src/extratorNotasCorretagem.py` (`processar_pdf`, `montar_tarefas`, `analisar_pasta_ou_zip`, helpers de tabela e texto)
- **Responsabilidade**: abrir PDF/ZIP, extrair data e operações, fallback `1-BOVESPA`, métricas por arquivo e página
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
- **Responsabilidade**: ThreadPool, parciais JSON, lock do reducer, chamada da deduplicação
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

- **Arquivos**: `src/webapp.py`
- **Responsabilidade**: UI, jobs, upload, OCR RapidOCR, download, reboot/shutdown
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
