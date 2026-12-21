# Arquitetura

## Architecture Analysis

### System Overview

Aplicação Python local, organizada como módulos planos em `src/`. O núcleo de extração e exportação atende à CLI e à interface FastAPI. A configuração e os mapeamentos são lidos de arquivos locais em `resouces/`; os dados intermediários e resultados são mantidos em memória como DataFrames/listas e gravados em arquivos. A interface de dashboard lê estatísticas JSON de execuções. Não foi identificado banco de dados.

### Architectural Style

Monólito modular de processo único, com entrypoints CLI e web. O processamento local pode ser sequencial ou dividido em workers/threading com gravação de resultados parciais e reconciliação; o recurso é controlado por feature flag. O desenho de Redis/containers em `docs/ARQUITETURA_ORQUESTRACAO.md` é proposta futura e não corresponde à implementação lida.

### Component Relationships

```mermaid
flowchart LR
  operador[Operador] --> cli[CLI]
  operador --> web[Interface FastAPI]
  cli --> config[Configuração e mapeamentos]
  web --> config
  cli --> core[Núcleo de extração]
  web --> core
  web --> ocr[OCR de dividendos]
  core --> orchestrator[Orquestração opcional]
  orchestrator --> workers[Workers locais e parciais]
  workers --> reducer[Reducer e deduplicação]
  core --> exports[CSV XLSX JSON]
  web --> exports
  core --> stats[Estatísticas de execução]
  stats --> dashboard[Dashboard FastAPI]
  exports --> filesystem[Filesystem local]
  config --> filesystem
```

Texto equivalente: CLI e interface web usam configuração e processamento central; a interface acrescenta rotas e OCR; o processamento pode passar pela orquestração local; os resultados são reconciliados e exportados para o filesystem; o dashboard consome os JSON estatísticos.

### Data Flow

1. A CLI ou a interface seleciona uma pasta, um ZIP ou arquivos enviados; configuração fornece caminhos, senha e preferências.
2. O núcleo abre os PDFs e extrai tabelas/texto, converte campos e resolve ticker por regras e arquivos de mapeamento.
3. Operações são deduplicadas/consolidadas por data e ordenadas; filtros selecionados são aplicados.
4. O núcleo exporta CSV/XLSX/JSON. Na interface web, o resultado também é serializado em preview e TSV; para notas, o preview é limitado a 400 linhas e o TSV abrange os registros completos.
5. O fluxo de dividendos recebe imagem, executa OCR, interpreta os trechos e ordena os registros para produzir tabela e TSV.
6. Métricas são gravadas como JSON para leitura pelo dashboard.

### Key Design Decisions

- **Núcleo compartilhado**: CLI e web reaproveitam as funções de extração e exportação; reduz duplicação do domínio, mas o núcleo e o arquivo web concentram muitas responsabilidades.
- **Filesystem como persistência**: configuração, mapeamentos, saídas, métricas e parciais são arquivos locais; não há banco ou camada de repositório.
- **Deduplicação central após extração**: quando há sobreposição, seleciona um grupo por data; a ordem estável de arquivos preserva o critério de desempate.
- **TSV para transferência**: a API fornece texto tabulado e o navegador chama Clipboard API; não depende de integração autenticada com Google Sheets.
- **Orquestração local**: workers processam PDFs e o reducer reconcilia parciais. O plano de Redis/Kubernetes está documentado como futuro, não implementado.

### Improvement Opportunities

- Separar responsabilidades do núcleo/web em módulos menores e explicitar contratos de dados e da API.
- Melhorar a descoberta visual e usabilidade da tabela, incluindo estados para mais de 400 linhas, sem alterar o conjunto integral usado na cópia.
- Testar diretamente interação de copiar/colar e verificar a consistência de cabeçalho, linhas, ordem e caracteres em navegadores.
- Tornar configuração sensível externa ao arquivo versionado, restringir exposição de rede e definir autenticação conforme o uso pretendido.
- Consolidar documentação e verificações de qualidade para que afirmativas de OCR, cobertura e SAST reflitam a implementação corrente.

## Interaction Diagrams

### Processamento de notas e cópia para planilha

```mermaid
sequenceDiagram
  participant U as Pessoa usuária
  participant W as Interface web
  participant C as Núcleo e configuração
  participant F as Filesystem
  participant B as Área de transferência
  U->>W: Envia PDFs ou seleciona pasta e filtros
  W->>C: Solicita processamento e acompanhamento
  C->>F: Lê PDFs e mapeamentos
  C->>C: Extrai, normaliza, ordena e reconcilia operações
  C->>F: Grava arquivo de exportação e estatísticas
  C-->>W: DataFrame completo
  W->>W: Prepara preview limitado e TSV completo
  W-->>U: Exibe tabela, cópia e download
  U->>W: Aciona copiar para Google Sheets
  W->>B: Escreve texto TSV pelo Clipboard API
  B-->>U: Conteúdo disponível para colar
```

Texto equivalente: a interface encaminha a seleção ao núcleo, que processa e exporta; a interface mantém preview e TSV do conjunto integral. O botão envia o TSV à área de transferência do navegador, não diretamente ao serviço Google Sheets.

### Extração de dividendos por imagem

```mermaid
sequenceDiagram
  participant U as Pessoa usuária
  participant W as Interface web
  participant O as OCR e parser
  U->>W: Envia imagem e data alternativa opcional
  W->>O: Reconhece texto e posição dos trechos
  O->>O: Agrupa campos, normaliza quantidade e ordena por data
  O-->>W: Registros e texto tabulado
  W-->>U: Preview e ação de copiar
```

Texto equivalente: o OCR e parser transformam trechos de imagem em registros; a página mostra o resultado e oferece cópia tabulada.
