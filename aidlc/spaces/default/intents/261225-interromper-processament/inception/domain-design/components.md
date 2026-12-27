# Componentes: interromper o processamento

Fontes: [requisitos](../requirements-analysis/requirements.md) (`requirements`), [histórias](../user-stories/stories.md) (`stories`), [respostas](domain-design-questions.md), `architecture` e `component-inventory` em `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/`, e [práticas](../practices-discovery/team-practices.md) (`team-practices`).

Cada componente existe nas versões Python e Rust, com o mesmo comportamento.

## Catálogo

```yaml
components:
  - name: ProcessingUI
    summary: Página no navegador que inicia, acompanha e interrompe processamentos
    behaviour: >
      Mostra o botão Interromper só com processamento ativo, nas duas abas; pede confirmação
      em Interromper, Reiniciar e Encerrar; consulta o estado ao abrir e enquanto há processamento;
      volta a mostrar o resultado anterior após interrupção. Mantida em duas cópias que mudam juntas.
    responsibilities:
      - estados e textos da tela
      - confirmações e acessibilidade
    depends_on:
      - component: ProcessingJobManager
        interaction: iniciar, consultar e interromper
        style: sync
      - component: ApplicationLifecycle
        interaction: reiniciar e encerrar
        style: sync
    dependents: []
    entities: []
  - name: ProcessingJobManager
    summary: Dono do processamento atual e da parada
    behaviour: >
      Aceita um único processamento por vez, entre notas e dividendos, e recusa um segundo.
      Guarda estado, progresso e resultado em memória. A parada é cooperativa: liga um sinal que o
      leitor consulta antes de cada arquivo; ao parar, apaga parciais e temporários, não exporta
      nem grava estatística. Durante a gravação final, a parada não se aplica.
    responsibilities:
      - um processamento por vez
      - estados e sinal de parada
      - resultado disponível após recarregar
    depends_on:
      - component: NotesExtraction
        interaction: executar a leitura de notas
        style: async
      - component: DividendImageReading
        interaction: executar a leitura de uma imagem
        style: async
    dependents:
      - component: ProcessingUI
        interaction: iniciar, consultar e interromper
      - component: ApplicationLifecycle
        interaction: interromper e aguardar antes de reiniciar ou encerrar
    entities:
      - name: ProcessingJob
        identifier: jobId
        attributes: [kind, status, progress, result, stopRequested, startedAt]
  - name: ApplicationLifecycle
    summary: Reinicia ou encerra a aplicação depois de parar o processamento
    behaviour: >
      Pede a parada ao ProcessingJobManager e só age depois de ela acontecer; se falhar, não age.
      Rust: substitui o processo no Mac e no Linux; no Windows abre um novo e encerra o atual.
      Python: processo auxiliar que vigia a mesma porta do servidor (8010 por padrão).
      Mantém as restrições de origem das rotas de sistema existentes.
    responsibilities:
      - reinício e encerramento
    depends_on:
      - component: ProcessingJobManager
        interaction: interromper e aguardar antes de agir
        style: sync
    dependents:
      - component: ProcessingUI
        interaction: reiniciar e encerrar
    entities: []
  - name: NotesExtraction
    summary: Leitura de notas, sequencial ou paralela, e exportação
    behaviour: >
      Consulta o sinal de parada antes de iniciar cada arquivo, nos dois modos; os arquivos já em
      leitura terminam. Se parado, não exporta. Componente existente que ganha a verificação.
    responsibilities:
      - leitura, deduplicação e exportação
    depends_on: []
    dependents:
      - component: ProcessingJobManager
        interaction: executar a leitura de notas
    entities: []
  - name: DividendImageReading
    summary: Leitura de imagens de extrato de dividendos
    behaviour: >
      A imagem em leitura termina; se houve pedido de parada, o resultado é descartado.
      Em Rust no Mac e no Linux roda os modelos do RapidOCR; distingue falha de imagem sem lançamentos.
    responsibilities:
      - OCR e interpretação dos lançamentos
    depends_on: []
    dependents:
      - component: ProcessingJobManager
        interaction: executar a leitura de uma imagem
    external_dependencies:
      - name: Modelos RapidOCR (ONNX)
        kind: other
        purpose: leitura local, sem serviço externo
    entities: []
```

## Diagrama

```mermaid
graph TD
  ProcessingUI -->|inicia, consulta, interrompe| ProcessingJobManager
  ProcessingUI -->|reinicia, encerra| ApplicationLifecycle
  ApplicationLifecycle -->|para antes de agir| ProcessingJobManager
  ProcessingJobManager -->|executa| NotesExtraction
  ProcessingJobManager -->|executa| DividendImageReading
```

Texto: a página fala com o gerenciador e com o ciclo de vida; o ciclo de vida pede a parada ao gerenciador; o gerenciador executa as duas leituras.

## Resumo

| Componente | Propósito | Depende de | Usado por | Entidades |
|---|---|---|---|---|
| ProcessingUI | Telas e confirmações | ProcessingJobManager, ApplicationLifecycle | Nenhum | Nenhuma |
| ProcessingJobManager | Processamento atual e parada | NotesExtraction, DividendImageReading | ProcessingUI, ApplicationLifecycle | ProcessingJob |
| ApplicationLifecycle | Reiniciar e encerrar | ProcessingJobManager | ProcessingUI | Nenhuma |
| NotesExtraction | Ler notas e exportar | Nenhum | ProcessingJobManager | Nenhuma |
| DividendImageReading | Ler imagens | Nenhum | ProcessingJobManager | Nenhuma |

## Entidades

| Entidade | Dono | Identificador | Atributos | Referências |
|---|---|---|---|---|
| ProcessingJob | ProcessingJobManager | jobId | kind, status, progress, result, stopRequested, startedAt | Nenhuma |

## Dependências externas

| Componente | Dependência | Tipo | Uso |
|---|---|---|---|
| DividendImageReading | Modelos RapidOCR (ONNX) | outro | OCR local |

## Por que cada um é separado

| Componente | Motivo |
|---|---|
| ProcessingUI | Ciclo próprio, em duas cópias |
| ProcessingJobManager | Dono único do estado e das regras de parada |
| ApplicationLifecycle | Depende do sistema operacional |
| NotesExtraction | Código existente, usado também pela linha de comando |
| DividendImageReading | Tecnologia própria, diferente por sistema |

Alternativa rejeitada: cada aba com o próprio controle (ver ADR-001).
