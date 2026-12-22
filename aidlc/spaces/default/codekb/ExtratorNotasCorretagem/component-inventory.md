# Inventário de Componentes

## Núcleo de Extração
- Localização: `src/extratorNotasCorretagem.py`
- Responsabilidade: listar PDFs/ZIP, extrair tabelas/texto, normalizar, mapear, reconciliar e exportar.
- Contrato: Data/Ticker/Operação/Quantidade/Preço mais metadados `_origem`, `_arquivo`, `_pagina`.
- Dependências: pdfplumber, pandas, config e filesystem.

## Interface Web
- Localização: `src/webapp.py`
- Responsabilidade: FastAPI, HTML/CSS/JS, OCR, uploads, jobs, status, tabela, cópia e download.
- Dependências: núcleo, config, feature flags, pandas, Pillow e filesystem.

## Dashboard de Estatísticas
- Localização: `src/stats_webapp.py`, `src/execution_stats.py`
- Responsabilidade: ler JSON de execução e servir resumo/página.
- Dependências: config, filesystem e FastAPI.

## Orquestrador Local
- Localização: `src/orchestration.py`
- Responsabilidade: tarefas numeradas, ThreadPoolExecutor, parciais, lock e reducer.
- Dependências: núcleo, feature flags, config e filesystem.

## Configuração e Feature Flags
- Localização: `src/config.py`, `src/feature_flags.py`
- Responsabilidade: ler `.properties`, resolver paths e escolher orquestração.

## Geração de Mapeamentos
- Localização: `src/collect_asset_descriptions.py`, `src/gerar_ticker_mapping.py`, `src/sanitize_tickers.py`, `src/review_unmapped_mappings.py`
- Responsabilidade: coletar descrições, heurísticas, fontes externas, validação e revisão.

## Utilitários de Validação
- Localização: `src/validations/`
- Responsabilidade: diagnósticos ad hoc de PDF, tabelas e mapeamentos.

## Recursos e Dados Locais
- Localização: `resouces/`
- Responsabilidade: config, entrada, saída, logs, estatísticas, jobs e mapeamentos.

## Suíte Automatizada
- Localização: `tests/`, `tests/e2e/`
- Responsabilidade: unitários, HTTP, orquestração, exportação, mapeamentos, dashboard e Playwright.

## Documentação
- Localização: `README.md`, `docs/`
- Responsabilidade: uso, arquitetura planejada, testes e operação.
