# Arquitetura

Trechos marcados como **inferência** não foram confirmados por execução.

## Architecture Analysis

### System Overview

O repositório contém duas implementações independentes do mesmo produto, que compartilham os arquivos de `resouces/`:

- **Python** (`src/`): processo único, com três entradas de usuário: CLI de extração (`src/extratorNotasCorretagem.py`), webapp FastAPI (`src/webapp.py`, porta 8010) e dashboard de estatísticas (`src/stats_webapp.py`, porta 8011).
- **Rust** (`rust/`): uma biblioteca com sete binários, entre eles as mesmas três entradas: `extrator`, `webapp` (axum, porta 8000) e `stats_webapp` (porta 8011).

O estado persistente é arquivo: configuração `.properties`, mapeamentos, logs, JSON de execução, parciais de job e planilhas em `resouces/`. O estado dos jobs web fica só na memória do processo.

### Architectural Style

A versão Python é um monólito modular por scripts. Não há pacote instalável (`src` sem `__init__.py`). A web importa o extrator no mesmo processo. O paralelo atual é `ThreadPoolExecutor` dentro do processo, com parciais em disco; Redis e workers em container estão só no plano em `docs/ARQUITETURA_ORQUESTRACAO.md`.

A versão Rust é um crate com módulos por responsabilidade e binários finos. O paralelo usa threads do sistema (`std::thread`) sobre uma fila em memória. Nenhuma das versões cria processos filhos para ler notas ou imagens. Os jobs web ficam em um gerenciador com um único lock por versão (`src/processing_jobs.py`, `rust/src/jobs.rs`).

A página web é a mesma nas duas versões, em duas cópias: `HTML_PAGE` em `src/webapp.py` e `rust/assets/notes.html`. Uma mudança de tela precisa ser feita nas duas.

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

Fallback textual (Python): a CLI e a web escolhem sequencial ou orquestrado via `feature_flags`; ambos chamam `extratorNotasCorretagem`; a orquestração grava parciais e chama a deduplicação do extrator; o dashboard lê JSON de estatísticas; todos leem `config` e `resouces/`.

```mermaid
flowchart TB
  rcli[bin extrator]
  rweb[bin webapp e web.rs]
  rdash[bin stats_webapp e dashboard.rs]
  rflags[flags.rs]
  rpipe[pipeline.rs]
  rorch[orchestration.rs]
  rcore[pdf extract ticker dedup]
  rexp[export.rs]
  rstats[stats.rs]
  rocr[ocr.rs e dividends.rs]
  rfiles[(resouces arquivos)]

  rcli --> rflags
  rcli --> rpipe
  rcli --> rexp
  rweb --> rflags
  rweb --> rpipe
  rweb --> rexp
  rweb --> rocr
  rpipe --> rorch
  rpipe --> rcore
  rorch --> rcore
  rpipe --> rstats
  rorch --> rstats
  rdash --> rstats
  rexp --> rfiles
  rstats --> rfiles
  rorch --> rfiles
```

Fallback textual (Rust): a CLI e a web consultam `flags.rs` e chamam `pipeline.rs`, que roda em sequência ou passa para `orchestration.rs`; os dois usam os mesmos módulos de PDF, extração, ticker e deduplicação; a exportação e as estatísticas gravam em `resouces/`; o OCR só é usado pela web.

### Data Flow

1. Entrada: pasta `resouces/inputNotasCorretagem/`, ZIP, PDF ou upload web.
2. `montar_tarefas` lista PDFs, aplica filtro de ano e ordena.
3. Cada PDF passa por `processar_pdf` (pdfplumber, tabelas, fallback de texto, ticker). Em Rust, a extração usa só o texto do PDF, com expressões regulares (`rust/src/extract.rs`).
4. Operações recebem `_origem`, `_arquivo`, `_pagina`.
5. `deduplicar_operacoes_sobrepostas` escolhe uma versão por data entre arquivos.
6. Filtro opcional de ticker; `ordenar_dados_por_data`; `exportar_dados`.
7. JSON de execução em `resouces/output/stats/`; log em `resouces/output/logs/`.

No caminho orquestrado, cada worker grava `resouces/output/jobs/{job_id}/parts/{indice}.json`; o reducer ordena pelo índice e só então deduplica. Esse `job_id` não é o mesmo do job web.

No extrato de dividendos: imagem → OCR → texto ordenado → linhas → payload para a página (sem planilha de notas e sem gravação em disco).

#### Ciclo de vida de um job web

| Aspecto | Python | Rust |
| --- | --- | --- |
| Gerenciador | `ProcessingJobManager` | `JobManager` |
| Execução | Uma thread daemon por job (rotas antigas: pool do servidor) | Uma `std::thread` por job |
| Paralelo de notas | `ThreadPoolExecutor`, entrega um arquivo por worker livre | N threads sobre fila |
| Jobs simultâneos | Um; o segundo recebe 409 | Um; idem |
| Estados | `queued`, `running`, `cancelling`, `cancelled`, `completed`, `failed`; fase `processing`/`writing` | Os mesmos |

A página consulta o status a cada 700 ms e retoma o job em andamento ao recarregar (`GET /api/process/current`).

#### Alcance da interrupção

O pedido liga um sinal e o status vira `cancelling`. O sinal é visto antes de cada arquivo, nunca no meio dele. O arquivo ou a imagem em leitura termina; só então o job apaga o envio temporário e os parciais e vira `cancelled`, sem planilha nem estatística. Há um ponto sem volta (`begin_commit`): depois dele o pedido é recusado.

| Consulta do sinal | Python | Rust |
| --- | --- | --- |
| Sequencial, antes de cada arquivo | `src/extratorNotasCorretagem.py:1321-1332` | `rust/src/pipeline.rs:141-146` |
| Paralelo, antes de entregar | `src/orchestration.py:274-285` | `rust/src/orchestration.rs:128-133` |
| Dentro do PDF | Não há (laço de páginas em 836) | Não há; o texto de todas as páginas sai numa chamada (`rust/src/pdf.rs:19`) |
| Dentro do OCR | Não há (`src/webapp.py:482`) | Não há (`rust/src/ocr.rs`) |

No Mac e no Linux, o OCR Rust roda sob um `Mutex` global com o motor. Os meios possíveis para parar no meio do arquivo (abandonar a thread, verificar mais fino, processo filho) estão no registro da intenção `261227-interrupcao-imediata`.

#### Gravação de saídas

- A planilha é gravada uma única vez, no fim, direto no nome final com data e hora em segundos; estatísticas também só no fim.
- Só os parciais da orquestração Python são atômicos (`src/orchestration.py:55-63`), e `_gravar_parcial` recria a pasta se ela não existir.
- Parciais e envios temporários de um job interrompido são apagados pelo próprio job.
- **Inferência**: encerrar o processo durante a gravação pode truncar planilha ou estatística.

### Key Design Decisions

- Extração heurística de PDF da Clear, com tabela de 11 colunas e fallback de texto, em vez de um parser oficial da B3.
- Mapeamento editável em `resouces/tickerMapping.properties`, com fuzzy para variação de espaço e grafia.
- Deduplicação por data entre arquivos, sem somar versões, porque compras iguais no mesmo dia não se distinguem de nota repetida.
- Feature flag com precedência: argumento da execução, `EXTRATOR_ORQUESTRATION`, `orchestration.enabled`, senão desligada. O arquivo distribuído atual liga a flag e pede 4 workers, então o modo paralelo é o padrão na prática.
- Jobs web em memória, um por vez, em thread própria; interrupção cooperativa entre arquivos, com ponto sem volta antes das gravações.
- Encerrar e reiniciar a web só quando o processo sobe pela CLI (`app.state.allow_shutdown` em Python, `allow_shutdown` em Rust); do contrário, 403.
- Reiniciar e Encerrar, com job ativo, bloqueiam novos inícios, pedem a parada e esperam sem prazo o job terminar; só então agem.
- O reinício Python usa um processo auxiliar, que espera a porta liberar e sobe a nova instância com os mesmos argumentos (`src/webapp.py:64-92`, 140-161).
- A versão Rust mantém rotas, nomes de arquivo e formato de estatísticas da versão Python, com o campo `implementation` para distinguir as execuções.

### Improvement Opportunities

- Separar extração, HTTP e HTML hoje concentrados em dois arquivos grandes na versão Python.
- Manter uma única fonte para a página web das duas versões.
- Permitir parar no meio de um arquivo ou de uma imagem.
- Unificar `resouces/` e `src/resouces/`.
- Tirar a senha do arquivo versionado.
- Declarar Playwright e pinar versões Python.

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

Fallback textual: o usuário dispara a CLI; a CLI lê a configuração, monta a lista de PDFs, extrai cada arquivo, deduplica datas, filtra ticker se pedido e exporta. A CLI Rust segue os mesmos passos.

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

Fallback textual: a orquestração numera as tarefas, os workers extraem cada PDF e gravam o parcial; o reducer junta na ordem do índice e aplica a mesma deduplicação do caminho sequencial. Em Rust, N threads retiram arquivos de uma fila compartilhada em vez de usar um pool.

### Job web de notas

```mermaid
sequenceDiagram
  participant B as Navegador
  participant API as webapp
  participant JOB as thread do job
  participant EXT as extrator ou orchestration

  B->>API: POST /api/process/start ou /api/process/input/start
  API->>JOB: inicia a thread
  API-->>B: job_id
  loop a cada 700 ms
    B->>API: GET /api/process/status/job_id
    API-->>B: progresso e workers
  end
  JOB->>EXT: extrai as notas
  EXT-->>JOB: operacoes
  JOB->>JOB: exporta a planilha
  B->>API: GET /api/download/filename
  API-->>B: arquivo
```

Fallback textual: a página inicia um job, consulta o status até terminar e baixa a planilha gerada em `resouces/output/`. O fluxo é o mesmo nas duas versões.

### Interrupção (Python e Rust)

```mermaid
sequenceDiagram
  participant B as Navegador
  participant API as webapp ou web.rs
  participant M as gerenciador de jobs
  participant JOB as thread do job
  participant R as leitura do arquivo ou imagem

  JOB->>R: le o arquivo atual
  B->>API: POST /api/process/cancel/job_id
  API->>M: request_stop
  API-->>B: cancelling
  R-->>JOB: termina a leitura
  JOB->>M: stop_requested
  JOB->>JOB: apaga envio e parciais
  JOB->>M: finish cancelled
  B->>API: GET status
  API-->>B: cancelled
```

Fallback textual: o pedido só liga um sinal. A thread do job termina a leitura em andamento, não inicia outra, apaga o que criou e marca `cancelled`. A página mostra "Interrompendo" até lá.

### Reinício e encerramento

```mermaid
sequenceDiagram
  participant B as Navegador
  participant API as webapp ou web.rs
  participant M as gerenciador de jobs
  participant S as acao do sistema

  B->>API: POST /api/system/reboot ou shutdown
  API->>M: block_starts e request_stop
  API-->>B: interrupting_job
  API->>M: wait_idle
  M-->>API: sem job ativo
  API->>S: reinicia ou encerra
```

Fallback textual: a rota bloqueia inícios, pede a parada e, em segundo plano, espera o job acabar. Se a parada falhar, a ação é cancelada e a página é avisada. Python reinicia com um processo auxiliar e encerra com `SIGTERM`; Rust usa `exec` (Unix) ou um novo processo (Windows) e `exit`.

### Extrato de dividendos

```mermaid
sequenceDiagram
  participant B as Navegador
  participant API as webapp
  participant OCR as motor de OCR
  participant P as parser de dividendos

  B->>API: POST /api/process-image
  API->>OCR: imagem
  OCR-->>API: textos
  API->>P: texto ordenado
  P-->>API: Data Ticker Tipo Quantidade Valor Recebido
  API-->>B: preview e sheets_text
```

Fallback textual: a imagem sobe para a API, que cria um job do tipo `image`; o OCR devolve o texto, o parser monta as linhas e a página mostra a tabela e o texto tabulado. Python usa RapidOCR; Rust usa o OCR do Windows ou `rapidocr_core` no Mac e no Linux.
