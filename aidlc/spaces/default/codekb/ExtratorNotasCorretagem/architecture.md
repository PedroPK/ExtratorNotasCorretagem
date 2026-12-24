# Arquitetura

## Architecture Analysis

### System Overview

Aplicação Python monolítica, de processo único, com três entradas de usuário: CLI de extração (`src/extratorNotasCorretagem.py`), webapp FastAPI (`src/webapp.py`, porta 8000) e dashboard de estatísticas (`src/stats_webapp.py`, porta 8011). O estado persistente é arquivo: configuração `.properties`, mapeamentos, logs, JSON de execução, parciais de job e planilhas em `resouces/`.

### Architectural Style

Monólito modular por scripts. Não há pacote instalável (`src` sem `__init__.py`). A web importa o extrator no mesmo processo. O paralelo atual é `ThreadPoolExecutor` dentro do processo, com parciais em disco; Redis e workers em container estão só no plano em `docs/ARQUITETURA_ORQUESTRACAO.md`.

### Component Relationships

```mermaid
flowchart TB
  cli[CLI extrator]
  web[Webapp FastAPI]
  dash[Dashboard stats]
  flags[feature_flags]
  cfg[config]
  orch[orchestration]
  ext[extratorNotasCorretagem]
  stats[execution_stats]
  maps[Utilitarios de mapeamento]
  files[(resouces arquivos)]

  cli --> flags
  cli --> cfg
  cli --> ext
  cli --> orch
  web --> flags
  web --> cfg
  web --> ext
  web --> orch
  dash --> stats
  orch --> ext
  orch --> flags
  ext --> cfg
  stats --> cfg
  maps --> cfg
  ext --> files
  orch --> files
  web --> files
  stats --> files
```

Fallback textual: a CLI e a web escolhem sequencial ou orquestrado via `feature_flags`; ambos chamam `extratorNotasCorretagem`; a orquestração grava parciais e chama a deduplicação do extrator; o dashboard lê JSON de estatísticas; todos leem `config` e `resouces/`.

### Data Flow

1. Entrada: pasta `resouces/inputNotasCorretagem/`, ZIP, PDF ou upload web.
2. `montar_tarefas` lista PDFs, aplica filtro de ano e ordena.
3. Cada PDF passa por `processar_pdf` (pdfplumber, tabelas, fallback de texto, ticker).
4. Operações recebem `_origem`, `_arquivo`, `_pagina`.
5. `deduplicar_operacoes_sobrepostas` escolhe uma versão por data entre arquivos.
6. Filtro opcional de ticker; `ordenar_dados_por_data`; `exportar_dados`.
7. JSON de execução em `resouces/output/stats/`; log em `resouces/output/logs/`.

No caminho orquestrado, cada worker grava `resouces/output/jobs/{job_id}/parts/{indice}.json`; o reducer ordena pelo índice e só então deduplica.

No extrato de dividendos: imagem → RapidOCR → texto ordenado por caixa → DataFrame → payload para a página (sem planilha de notas).

### Key Design Decisions

- Extração heurística de PDF da Clear, com tabela de 11 colunas e fallback de texto, em vez de um parser oficial da B3.
- Mapeamento editável em `resouces/tickerMapping.properties`, com fuzzy para variação de espaço e grafia.
- Deduplicação por data entre arquivos, sem somar versões, porque compras iguais no mesmo dia não se distinguem de nota repetida.
- Feature flag com precedência: argumento da execução, `EXTRATOR_ORQUESTRATION`, `orchestration.enabled`, senão desligada. O arquivo distribuído atual liga a flag e pede 4 workers.
- Jobs web em memória (`_PROCESS_JOBS`) e thread daemon; cancelamento cooperativo após o arquivo atual.
- Encerrar e reiniciar a web só quando o processo sobe pela CLI (`app.state.allow_shutdown`).

### Improvement Opportunities

- Separar extração, HTTP e HTML hoje concentrados em dois arquivos grandes.
- Unificar `resouces/` e `src/resouces/`.
- Tirar a senha do arquivo versionado.
- Declarar Playwright e pinar versões.
- Completar o plano de fila/Redis só se o porte Rust precisar do mesmo desenho; o comportamento atual é o ThreadPool local.

## Interaction Diagrams

### Extração sequencial (CLI)

```mermaid
sequenceDiagram
  participant U as Usuario
  participant CLI as extratorNotasCorretagem
  participant CFG as config
  participant PDF as processar_pdf
  participant DED as deduplicar_operacoes_sobrepostas
  participant EXP as exportar_dados

  U->>CLI: python src/extratorNotasCorretagem.py
  CLI->>CFG: get_config e pasta de entrada
  CLI->>CLI: montar_tarefas
  loop cada PDF
    CLI->>PDF: processar_pdf
    PDF-->>CLI: operacoes com origem e pagina
  end
  CLI->>DED: lista unica
  DED-->>CLI: operacoes reconciliadas
  CLI->>CLI: filtro de ticker
  CLI->>EXP: DataFrame
  EXP-->>U: CSV XLSX ou JSON
```

Fallback textual: o usuário dispara a CLI; a CLI lê a configuração, monta a lista de PDFs, extrai cada arquivo, deduplica datas, filtra ticker se pedido e exporta.

### Extração orquestrada

```mermaid
sequenceDiagram
  participant CLI as CLI ou webapp
  participant ORCH as analisar_pasta_orquestrada
  participant W as ThreadPoolExecutor
  participant PDF as processar_pdf
  participant DISK as jobs parts
  participant RED as reduzir_parciais

  CLI->>ORCH: caminho filtros workers
  ORCH->>ORCH: montar_tarefas
  ORCH->>W: uma tarefa por PDF
  W->>PDF: processar_pdf
  PDF-->>W: operacoes
  W->>DISK: parts indice json
  W-->>ORCH: parcial
  ORCH->>RED: parciais ordenados
  RED->>RED: deduplicar_operacoes_sobrepostas
  RED-->>CLI: DataFrame
```

Fallback textual: a orquestração numera as tarefas, os workers extraem cada PDF e gravam o parcial; o reducer junta na ordem do índice e aplica a mesma deduplicação do caminho sequencial.

### Job web de notas

```mermaid
sequenceDiagram
  participant B as Navegador
  participant API as webapp
  participant JOB as thread do job
  participant EXT as extrator ou orchestration

  B->>API: POST /api/process/start ou /api/process/input/start
  API-->>B: job_id
  API->>JOB: _run_processing_job
  loop polling
    B->>API: GET /api/process/status/job_id
    API-->>B: progresso workers eta
  end
  JOB->>EXT: analisar_pasta
  EXT-->>JOB: DataFrame
  JOB->>JOB: exportar_dados
  B->>API: GET /api/download/filename
  API-->>B: arquivo
```

Fallback textual: a página inicia um job, consulta o status até terminar e baixa a planilha gerada em `resouces/output/`.

### Extrato de dividendos

```mermaid
sequenceDiagram
  participant B as Navegador
  participant API as webapp
  participant OCR as RapidOCR
  participant P as parser de dividendos

  B->>API: POST /api/process-image
  API->>OCR: imagem PNG
  OCR-->>API: textos e caixas
  API->>P: texto ordenado
  P-->>API: Data Ticker Tipo Quantidade Valor Recebido
  API-->>B: preview e sheets_text
```

Fallback textual: a imagem sobe para a API, o OCR devolve o texto, o parser monta as linhas de dividendo e a página mostra a tabela e o texto tabulado.
