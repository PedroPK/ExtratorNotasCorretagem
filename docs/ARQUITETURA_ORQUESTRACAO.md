# Arquitetura de containers, fila e reconciliação

Plano do item 21. Ainda não está implantado. O processamento de hoje continua sequencial em `analisar_pasta_ou_zip`.

O objetivo é processar vários PDFs ao mesmo tempo, um arquivo por worker, e só depois aplicar a mesma regra de data repetida que já existe em `deduplicar_operacoes_sobrepostas`.

## Situação atual

Um processo lê os PDFs em ordem (`name`, `mtime` ou `ctime`). Cada operação guarda `_origem`, `_arquivo` e `_pagina`. Quando o laço termina, a deduplicação escolhe uma versão por data e a planilha é exportada.

```mermaid
flowchart LR
  entrada[Pasta ou upload] --> laço[Laço sequencial]
  laço --> pdf[processar_pdf]
  pdf --> lista[Lista única de operações]
  lista --> dedup[deduplicar_operacoes_sobrepostas]
  dedup --> saida[Planilha]
```

O gargalo é o laço: o PDF seguinte espera o anterior acabar. A deduplicação já está correta para um processo só. O desenho abaixo reparte a leitura e mantém essa função como único ponto de conciliação.

## Papéis

| Peça | Responsabilidade | Réplicas |
| --- | --- | --- |
| Web | Recebe a pasta ou o upload, numera as tarefas, acompanha o job e entrega a planilha | 1 |
| Fila | Uma tarefa por PDF, com índice estável | Redis |
| Worker | Executa `processar_pdf` no PDF inteiro e grava o parcial | 0 a N |
| Volume do job | Parciais, lock do reducer e planilha | PVC compartilhado |
| Reducer | Junta os parciais na ordem do índice e chama a deduplicação atual | 1 por job |

A aba de extrato de dividendos fica na web. É uma imagem por vez e não entra nesta fila.

```mermaid
flowchart TB
  usuario[Usuário] --> web[Web]
  web --> fila[Fila Redis]
  fila --> w1[Worker]
  fila --> w2[Worker]
  fila --> wn[Worker]
  w1 --> volume[Volume do job]
  w2 --> volume
  wn --> volume
  volume --> reducer[Reducer]
  reducer --> dedup[deduplicar_operacoes_sobrepostas]
  dedup --> planilha[Planilha]
  web --> planilha
```

## Contrato de cada parcial

O worker não descarta data. Ele grava só o que `processar_pdf` já produz, mais o índice definido antes do envio.

Caminho: `jobs/{job_id}/parts/{indice}.json`

```json
{
  "job_id": "ab12",
  "index": 3,
  "file_name": "Clear_2024_04.pdf",
  "origin": "resouces/inputNotasCorretagem/Clear_2024_04.pdf",
  "status": "success",
  "operations": [
    {
      "Data": "02/04/2024",
      "Ticker": "PSSA3",
      "Operação": "C",
      "Quantidade": "100",
      "Preço": "28,40",
      "_origem": "resouces/inputNotasCorretagem/Clear_2024_04.pdf",
      "_arquivo": "Clear_2024_04.pdf",
      "_pagina": 1
    }
  ]
}
```

Um PDF inteiro fica no mesmo worker. Continuações de página da mesma nota dependem da ordem das páginas dentro desse arquivo. Repartir páginas do mesmo PDF entre containers quebraria essa leitura.

Retentativa regrava o mesmo `{indice}.json`. A escrita nova substitui a anterior.

## Ordem estável

No empate de quantidade, a regra atual fica com a primeira extração. Em paralelo, “quem terminou antes” muda de uma execução para outra.

A web numera as tarefas com o mesmo critério da CLI antes de enfileirar. Esse número é o `ordem` que a deduplicação já usa. O reducer ordena os parciais por índice e só então chama `deduplicar_operacoes_sobrepostas`. O empate fica igual ao do laço sequencial.

```mermaid
sequenceDiagram
  participant U as Usuário
  participant Web
  participant Fila as Fila
  participant W as Workers
  participant R as Reducer

  U->>Web: Pasta ou upload, ano, ticker, ordem
  Web->>Web: Lista PDFs e atribui índice
  Web->>Fila: Uma tarefa por PDF
  par Arquivos independentes
    Fila->>W: PDF inteiro
    W->>W: processar_pdf
    W->>Web: parts/indice.json
  end
  Web->>R: Todos os índices presentes
  R->>R: Ordena por índice
  R->>R: deduplicar_operacoes_sobrepostas
  R->>U: Planilha única
```

## Reconciliação de duplicidades

A regra do item 22 não muda. Ela roda uma vez, no reducer, sobre a lista já ordenada.

- Páginas seguintes do mesmo arquivo, com a mesma data e sem outro pregão no meio, são continuação e permanecem juntas.
- Se a mesma data aparecer em outro arquivo, fica o trecho com mais operações.
- No empate, fica o índice menor.
- As duas versões não são misturadas.

```mermaid
flowchart TD
  entrada[Operações ordenadas por índice] --> segmento[Agrupa trecho contínuo por origem e data]
  segmento --> unica{Uma versão dessa data?}
  unica -->|Sim| mantem[Mantém o trecho]
  unica -->|Não| compara[Compara quantidade de operações]
  compara --> maior[Fica o trecho maior]
  compara --> empate[Quantidade igual: fica o menor índice]
  maior --> exporta[Copia Data, Ticker, Operação, Quantidade e Preço]
  empate --> exporta
  mantem --> exporta
```

O reducer só começa quando todo índice esperado tem parcial, inclusive parcial de erro. Um lock `jobs/{job_id}/reduce.lock` impede uma segunda exportação se dois sinais de conclusão chegarem juntos.

Estado do job (progresso, cancelamento, resultado) fica no Redis. O dicionário em memória de `webapp.py` não atravessa pods.

## Cluster

Uma imagem só. A web sobe com `python src/webapp.py`. O worker sobe com o comando da fila. O mapeamento de tickers, a senha do PDF e as pastas de `resouces/` vêm de ConfigMap e do volume.

```mermaid
flowchart TB
  subgraph cluster[Namespace extrator]
    svc[Service da web]
    webdep[Deployment web: 1 réplica]
    workers[Deployment workers]
    keda[KEDA ScaledObject]
    redis[Redis]
    pvc[PVC de jobs, entrada e saída]
    svc --> webdep
    webdep --> redis
    webdep --> pvc
    keda --> workers
    redis --> keda
    workers --> redis
    workers --> pvc
  end
  usuario[Navegador] --> svc
```

Escala pela profundidade da fila, não pela CPU da web. PDF com pdfplumber é CPU: cada worker ocupa um núcleo enquanto lê. O teto de réplicas fica perto da quantidade de CPUs do nó. Com a fila vazia, os workers voltam a zero. A web permanece em uma réplica.

| Objeto | Função |
| --- | --- |
| Deployment web | API, páginas e criação do job |
| Deployment workers | Consome a fila |
| Service | Expõe a web |
| Redis | Fila e estado do job |
| PVC | PDFs, parciais, logs, estatísticas e planilha |
| ConfigMap | `application.properties` e mapeamento de tickers |
| ScaledObject | Sobe workers enquanto houver tarefa |

Cluster local previsto: Docker Desktop ou k3d. A imagem e os manifests entram nas etapas abaixo. Até lá, a CLI e a web locais seguem o laço sequencial.

## Etapas

1. Contrato do parcial e teste que compara o lote sequencial com a junção por índice.
2. Redis e workers no mesmo código, ainda sem cluster. A web acompanha o job por esse estado.
3. Imagem Docker com `resouces/requirements.txt` e volume de `resouces/`.
4. Manifests do quadro acima.
5. A mesma pasta processada na web local e no cluster gera a mesma planilha.

## Fora deste desenho

- Dividir as páginas de um único PDF entre workers.
- Deduplicar dentro do worker.
- Usar o horário de término como desempate.
- Colocar o OCR de dividendos na fila de notas.
