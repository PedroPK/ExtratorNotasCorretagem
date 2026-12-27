# Especificação: interromper, reiniciar e encerrar em Rust (U3)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [histórias por parte](../../../inception/units-generation/unit-of-work-story-map.md) (`unit-of-work-story-map`), [histórias](../../../inception/user-stories/stories.md) (`stories`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`) e [telas](../../../inception/refined-mockups/mockups.md). Regras em [rules.md](rules.md) e dados em [entities.md](entities.md).

Implementa em Rust US1.1, US1.2, US1.3, US2.1, US2.2, US3.1 e US3.2. A leitura de imagem no Mac e no Linux é da U4.

## Fluxo: interromper

1. O início cria o job (BR3.1); a página mostra o botão (BR1.1).
2. O pedido confirmado liga o sinal (BR2.3).
3. A leitura não inicia arquivos novos (BR2.1); a imagem em leitura termina (BR2.4).
4. O ponto sem volta recusa, os temporários são apagados e o job vira cancelled (BR2.2).

## Fluxo: Reiniciar ou Encerrar

1. A página confirma, se houver job ativo (BR1.1).
2. O servidor registra a ação, pede a parada e responde (BR4.1).
3. Sem job ativo, encerra ou reinicia (BR4.2). Falha: não age e informa.
4. A nova instância responde com outro boot_id e a página recarrega vazia (BR4.3).

## Estados do job

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running
  queued --> cancelling
  running --> cancelling: pedido aceito
  running --> completed
  running --> failed
  cancelling --> cancelled
  cancelling --> failed: erro ao encerrar a parada
```

Texto: os mesmos estados da versão Python; cancelling só vira failed quando o próprio encerramento da parada dá erro.

## Relação entre entidades

```mermaid
erDiagram
  AppAction |o--o| ProcessingJob : "espera terminar"
  ProcessingJob {
    string job_id
    string status
  }
  AppAction {
    string app_action
    string boot_id
  }
```

Texto: uma ação do sistema espera no máximo um job ativo.

## Para o código e os testes

- O gerenciador de jobs fica em um módulo próprio, usado por todas as rotas.
- A ação de encerrar e reiniciar precisa poder ser substituída nos testes, para nenhum teste matar o próprio processo.
- A porta padrão do Rust (8000) não muda.

## Resumo das regras

Página e contrato: BR1.1, BR1.2. Parada: BR2.1 a BR2.4. Um por vez: BR3.1, BR3.2. Sistema: BR4.1 a BR4.3. Entrada, ordenação e demonstração: BR5.1 a BR5.3.
