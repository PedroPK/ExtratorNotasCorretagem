# Especificação: restante do Python (U2)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [histórias por parte](../../../inception/units-generation/unit-of-work-story-map.md) (`unit-of-work-story-map`), [histórias](../../../inception/user-stories/stories.md) (`stories`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`) e [telas](../../../inception/refined-mockups/mockups.md). Regras em [rules.md](rules.md) e dados em [entities.md](entities.md).

Implementa US1.2, US2.1, US2.2, US3.1 e US3.2 em Python. Na aba de dividendos, retoma o que a US1.3 define para notas.

## Operações que a U2 acrescenta ao gerenciador

| Operação | O que faz |
|---|---|
| processamento atual | devolve o job mais recente desde que o servidor subiu |
| bloquear inícios | registra a ação do sistema, sob o mesmo lock do início |
| liberar inícios | limpa a ação e guarda o motivo da falha |
| esperar ficar livre | retorna quando não há job ativo |
| falhar a parada (job_id, motivo) | leva de cancelling para failed quando o encerramento da parada dá erro inesperado ou a thread acaba sem status final (BR3.5) |

## Fluxo: interromper uma imagem

1. A pessoa envia a imagem; o servidor valida e cria o job (BR1.1, BR2.1).
2. A página mostra o botão, pede confirmação e envia o pedido (BR1.3).
3. A leitura termina; o ponto sem volta devolve falso e o resultado é descartado (BR1.2).
4. A página mostra "Interrompido" e restaura a tabela anterior (BR1.3).

Se a leitura terminar antes do pedido, o resultado é mostrado com o aviso de término (BR1.4 para os casos sem lançamentos ou com falha).

## Fluxo: Reiniciar ou Encerrar

1. A pessoa clica. A página consulta o processamento atual e, se houver um ativo, pede confirmação (BR3.1).
2. O servidor registra a ação, pede a parada e responde (BR3.2).
3. A página mostra Interrompendo, desativa os controles e acompanha (BR3.7). O servidor espera o job terminar (BR3.3). No encerramento, a página só anuncia o fim quando o servidor para de responder.
4. Job concluído ou interrompido, mesmo com sobra de arquivo: o servidor age (BR3.4). No reinício, cria o processo auxiliar na porta certa (BR3.8) e encerra o atual.
5. A nova instância responde com outro boot_id e a página recarrega vazia (BR3.9).

Falha: o servidor não age, libera os inícios e a página mostra o motivo (BR3.5). Uma segunda ação segue a BR3.6.

```mermaid
stateDiagram-v2
  [*] --> livre
  livre --> pendente: Reiniciar ou Encerrar
  pendente --> executando: sem job ativo
  pendente --> livre: falha da interrupção
  executando --> livre: falha do reinício
  executando --> [*]
```

Texto: livre vai para pendente no pedido; pendente vai para executando quando não há job ativo, ou volta a livre se a interrupção falhar; executando encerra a instância, ou volta a livre se o reinício falhar.

## Fluxo: outra aba, outra janela e recarga

1. Ao abrir, a página consulta o processamento atual, incluindo a ação do sistema pendente (BR4.1).
2. Antes de Processar, consulta de novo; se houver job ativo, passa a acompanhá-lo (BR2.3).
3. Com um job ativo, as abas Notas e Dividendos ficam com Processar desativado e Interromper visível; a do outro tipo mostra o aviso (BR2.4).
4. Ao terminar um job acompanhado, mostra o resultado, o aviso ou o erro (BR4.2).

As rotas antigas, que respondem no fim, passam pelo mesmo gerenciador (BR2.2).

## Estados do job

Os da U1. Um acréscimo: cancelling vai para failed somente quando a própria interrupção dá erro (BR3.5).

## Relação entre entidades

```mermaid
erDiagram
  AppAction |o--o| ProcessingJob : "espera terminar"
  ProcessingJob {
    string job_id
    string kind
    string status
  }
  AppAction {
    string app_action
    string app_action_error
    string boot_id
  }
```

Texto: uma ação do sistema espera no máximo um job ativo.

## Resumo das regras

Dividendos: BR1.1 a BR1.4. Um por vez: BR2.1 a BR2.4. Reiniciar e Encerrar: BR3.1 a BR3.9. Recarga: BR4.1 e BR4.2. Demonstração: BR5.1. Teclado e anúncio das mudanças de estado seguem o que a U1 já faz (NFR6).
