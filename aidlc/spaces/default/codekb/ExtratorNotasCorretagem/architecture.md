# Arquitetura

## Visão do sistema

Aplicação Python local modular, executada como CLI ou dois servidores FastAPI. Não há banco de dados: dados transitam em objetos pandas, arquivos locais e JSON.

## Estilo arquitetural

Monólito modular de processo único. `extratorNotasCorretagem.py` é o núcleo. `webapp.py` integra HTTP, HTML/JS, OCR e jobs. `stats_webapp.py` é outro processo de leitura histórica. A orquestração opcional paraleliza PDFs com `ThreadPoolExecutor`, parciais e reducer.

## Relações entre componentes

```mermaid
flowchart LR
  U[Usuária ou operador] --> W[FastAPI webapp]
  U --> C[CLI extrator]
  U --> D[Dashboard FastAPI]
  C --> N[Núcleo de PDF e pandas]
  W --> N
  W --> O[OCR RapidOCR]
  N --> M[Configuração e mapeamento]
  N --> F[Filesystem]
  W --> F
  D --> E[Agregador de estatísticas]
  E --> F
  N --> X[CSV, XLSX, JSON]
  X --> W
```

Texto equivalente: usuário acessa CLI ou web; ambos chegam ao núcleo de notas; OCR é fluxo separado da web; o dashboard lê JSON histórico do filesystem.

## Fluxo de notas

```mermaid
sequenceDiagram
  participant U as Usuária
  participant W as FastAPI
  participant N as Núcleo
  participant P as PDF/ZIP
  participant F as Filesystem
  U->>W: Upload/pasta + filtros
  W->>N: montar/analisar
  N->>P: Ler páginas/tabelas
  N->>N: Normalizar, ticker, deduplicar
  N->>F: Exportar CSV/XLSX/JSON
  N-->>W: preview + all_rows + metadados
  W-->>U: HTML/JSON
```

Texto equivalente: entrada chega ao núcleo, dados são extraídos/reconciliados, a exportação é escrita e o conjunto integral é devolvido ao navegador.

## Orquestração atual

A feature flag escolhe laço sequencial ou paralelo. No paralelo, tarefas recebem índice estável, são processadas por threads, gravam partes JSON em `resouces/output/jobs/{job_id}/parts/{index}.json` e são juntadas em índice antes da deduplicação. Job e cancelamento ficam em memória. Redis/Kubernetes em `docs/ARQUITETURA_ORQUESTRACAO.md` são planejados, não implementados.

```mermaid
flowchart TD
  I[Entrada PDF/ZIP] --> T[Lista por name, mtime ou ctime]
  T --> F{Orquestração habilitada?}
  F -->|Não| S[Laço sequencial]
  F -->|Sim| P[ThreadPoolExecutor]
  S --> R[Deduplicação por data]
  P --> J[Parciais JSON]
  J --> V[Ordenar por índice]
  V --> R
  R --> X[Exportação]
```

Texto equivalente: os modos convergem na mesma deduplicação e exportação.

## Decisões e limites

- pandas é a representação intermediária central.
- O payload separa `preview_rows` limitado e `all_rows` completo.
- TSV é construído no navegador.
- Exportações são servidas por `GET /api/download/{filename}`.
- Jobs usam memória e filesystem.
- Reinício pode perder estado de jobs.
- `src/webapp.py` concentra muitas responsabilidades.
- Não há OpenAPI YAML versionado separado.
- Upload, exposição de rede e shutdown/reboot não têm políticas completas de autenticação/limite.
