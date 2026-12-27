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

A versão Rust é um crate com módulos por responsabilidade e binários finos. O paralelo usa threads do sistema (`std::thread`) sobre uma fila em memória. Nenhuma das versões cria processos filhos para ler notas.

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
| Registro | `_PROCESS_JOBS` (`src/webapp.py:50`), nunca limpo | Mapa em memória (`rust/src/web.rs:36`), nunca limpo |
| Execução | Uma thread daemon por job (2333-2428) | Uma `std::thread` por job (315-379) |
| Limite de jobs simultâneos | Nenhum | Nenhum |
| Estados | `queued`, `running`, `cancelling`, `cancelled`, `completed`, `failed` | Os mesmos; `cancelled` hoje não é alcançado |
| Tempo e previsão | Calculados | Sempre `0` e `null` (494-495) |
| Ordem no paralelo | Ordem da lista | Do último para o primeiro (`rust/src/orchestration.rs:122`) |

A página consulta o status a cada 700 ms. O identificador do job só existe na memória da página: ao recarregar, o job continua no servidor, mas a página não o recupera (`src/webapp.py:1630`, 2145-2148).

#### Alcance do cancelamento

| Situação ao pedir o cancelamento | Python sequencial | Python paralelo (padrão) | Rust |
| --- | --- | --- | --- |
| Arquivos ainda não iniciados | Não são lidos | São lidos, se já enviados ao pool | São lidos |
| PDF em leitura | Vai até o fim | Vai até o fim | Vai até o fim |
| Planilha | Gravada com o parcial | Gravada com o que foi lido | Gravada completa |
| Estado final | `cancelled` | `cancelled` | `completed` |
| Estatística gravada | `completed` | `cancelled` | `completed` |

- **Python**: a rota liga `cancel_requested` (`src/webapp.py:2704-2733`). O modo sequencial verifica uma vez por arquivo (`src/extratorNotasCorretagem.py:1270-1282`). O paralelo só verifica no laço de envio ao pool (`src/orchestration.py:258-264`), que termina quase de imediato. Não há verificação entre a extração e a exportação (`src/webapp.py:2289-2313`).
- **Rust**: `cancel_job` só altera o JSON do job (`rust/src/web.rs:501-514`). A `AtomicBool` verificada em `rust/src/pipeline.rs:60` e `rust/src/orchestration.rs:117` nunca é ligada.
- Nenhum elemento da página chama a rota de cancelamento em nenhuma das versões.
- A leitura de imagem de dividendos não é um job e não tem ponto de parada.

#### Gravação de saídas

- A planilha é gravada uma única vez, no fim, direto no nome final com data e hora em segundos. As anteriores ficam intactas; duas exportações no mesmo segundo se sobrescrevem.
- As estatísticas também são gravadas só no fim.
- Só os parciais da orquestração Python são atômicos (`src/orchestration.py:55-63`). **Inferência**: encerrar o processo durante a gravação pode deixar uma planilha ou estatística truncada.
- Os parciais de job nunca são apagados. Uploads temporários são removidos em Python (`src/webapp.py:2426-2428`) e não são removidos em Rust (`rust/src/web.rs:184`).

#### Resultado na tela

A tabela de notas é apagada ao iniciar um novo processamento (`src/webapp.py:2099`) e em "Limpar" (1989). Os dados também estão no `result` do job, em memória no servidor, e na planilha em disco, mas nenhum código os exibe de novo. O resultado de dividendos só existe na página.

As duas abas podem processar ao mesmo tempo. Elas compartilham a variável `activeJobId` (1148, 1551, 1578, 2116, 2136): a que termina primeiro apaga a marca da outra e libera o encerramento pela aba de dividendos.

### Key Design Decisions

- Extração heurística de PDF da Clear, com tabela de 11 colunas e fallback de texto, em vez de um parser oficial da B3.
- Mapeamento editável em `resouces/tickerMapping.properties`, com fuzzy para variação de espaço e grafia.
- Deduplicação por data entre arquivos, sem somar versões, porque compras iguais no mesmo dia não se distinguem de nota repetida.
- Feature flag com precedência: argumento da execução, `EXTRATOR_ORQUESTRATION`, `orchestration.enabled`, senão desligada. O arquivo distribuído atual liga a flag e pede 4 workers, então o modo paralelo é o padrão na prática.
- Jobs web em memória e thread própria; cancelamento cooperativo, com o alcance descrito acima.
- Encerrar e reiniciar a web só quando o processo sobe pela CLI (`app.state.allow_shutdown` em Python, `allow_shutdown` em Rust); do contrário, 403.
- Só o reinício é recusado pelo servidor com job ativo (409). O encerramento não verifica jobs; a proteção é da página.
- O reinício Python usa um processo auxiliar, que espera a porta liberar e sobe a nova instância com os mesmos argumentos (`src/webapp.py:64-92`, 140-161).
- A versão Rust mantém rotas, nomes de arquivo e formato de estatísticas da versão Python, com o campo `implementation` para distinguir as execuções.

### Improvement Opportunities

- Separar extração, HTTP e HTML hoje concentrados em dois arquivos grandes na versão Python.
- Manter uma única fonte para a página web das duas versões.
- Ligar o pedido de cancelamento Rust à bandeira que o processamento já verifica.
- Dar ao modo paralelo Python um ponto de verificação dentro dos workers.
- Separar "extrair" de "publicar resultado", para que um job cancelado não grave planilha.
- Implementar o reinício Rust.
- Alinhar a porta usada pelo reinício Python com a porta padrão do servidor.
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

### Cancelamento em Python

```mermaid
sequenceDiagram
  participant C as Cliente HTTP
  participant API as webapp.py
  participant JOB as thread do job
  participant W as workers do pool
  participant DISK as resouces output

  C->>API: POST /api/process/cancel/job_id
  API->>API: cancel_requested ligado
  API-->>C: cancelling
  alt modo sequencial
    JOB->>JOB: termina o PDF atual
    JOB->>JOB: ve o pedido antes do proximo arquivo
  else modo paralelo
    W->>W: le todos os PDFs ja enviados
    W-->>JOB: todos os parciais
  end
  JOB->>DISK: grava a planilha com o que foi lido
  JOB->>API: status cancelled com resultado
```

Fallback textual: o pedido só liga uma marca. No modo sequencial, o job para antes do próximo arquivo. No paralelo, os workers leem todos os arquivos já enviados. Nos dois casos, a planilha é gravada e o job termina como `cancelled`. A página não oferece esse pedido hoje.

### Cancelamento em Rust

```mermaid
sequenceDiagram
  participant C as Cliente HTTP
  participant API as web.rs
  participant JOB as thread do job
  participant DISK as resouces output

  C->>API: POST /api/process/cancel/job_id
  API->>API: status cancelling no JSON
  API-->>C: cancelling
  Note over JOB: a bandeira AtomicBool continua desligada
  JOB->>JOB: le todos os arquivos
  JOB->>DISK: grava a planilha completa
  JOB->>API: status completed
```

Fallback textual: o pedido muda apenas o texto do status. O job não o percebe, lê todos os arquivos, grava a planilha completa e termina como `completed`.

### Reinício

```mermaid
sequenceDiagram
  participant B as Navegador
  participant PY as webapp.py
  participant H as processo auxiliar
  participant N as nova instancia
  participant RS as web.rs

  B->>PY: POST /api/system/reboot
  alt job running ou cancelling
    PY-->>B: 409
  else sem job ativo
    PY->>H: abre o auxiliar
    PY-->>B: rebooting
    PY->>PY: SIGTERM apos 0,6 s
    H->>H: espera a porta liberar
    H->>N: sobe com os mesmos argumentos
    B->>N: health com novo boot_id
    B->>B: recarrega a pagina
  end
  B->>RS: POST /api/system/reboot
  alt job queued running ou cancelling
    RS-->>B: 409
  else sem job ativo
    RS-->>B: rebooting sem reiniciar
    B->>B: apos 30 s avisa que nao respondeu
  end
```

Fallback textual: em Python, o servidor recusa com 409 se houver job ativo; do contrário, um processo auxiliar espera a porta e sobe a nova instância, e a página recarrega ao ver outro `boot_id`. Em Rust, a rota responde que está reiniciando, mas o processo continua o mesmo e a página desiste após 30 s.

### Encerramento

```mermaid
sequenceDiagram
  participant B as Navegador
  participant PY as webapp.py
  participant RS as web.rs

  B->>B: recusa se conhece um job ativo
  B->>PY: POST /api/system/shutdown
  PY-->>B: shutting_down
  PY->>PY: SIGTERM apos 0,8 s
  B->>RS: POST /api/system/shutdown
  RS-->>B: shutting_down
  RS->>RS: exit 0 apos 400 ms
```

Fallback textual: a página recusa o encerramento quando conhece um job ativo, mas o servidor não verifica. Python envia `SIGTERM` a si mesmo; Rust sai imediatamente. As threads de extração morrem com o processo.

**Inferência** sobre os sistemas: no Windows, `SIGTERM` por `os.kill` encerra o processo Python na hora; no Mac e no Linux, o uvicorn encerra de forma ordenada e pode esperar uma requisição aberta, como a leitura de uma imagem. Em Rust o comportamento é o mesmo nos três.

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

Fallback textual: a imagem sobe para a API, o OCR devolve o texto, o parser monta as linhas de dividendo e a página mostra a tabela e o texto tabulado. Tudo ocorre em uma única requisição. Python usa RapidOCR em uma thread separada; Rust usa o OCR do Windows dentro do próprio handler e devolve texto vazio nos outros sistemas.
