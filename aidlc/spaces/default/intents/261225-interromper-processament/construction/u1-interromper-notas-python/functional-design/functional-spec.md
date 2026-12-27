# Especificação: interromper a leitura de notas em Python (U1)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [histórias por parte](../../../inception/units-generation/unit-of-work-story-map.md) (`unit-of-work-story-map`), [histórias](../../../inception/user-stories/stories.md) (`stories`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`) e [telas](../../../inception/refined-mockups/mockups.md). Regras em [rules.md](rules.md) e dados em [entities.md](entities.md).

Implementa US1.1 e US1.3 (notas). É a fatia inicial de ponta a ponta.

## Fluxo: interromper

1. A pessoa inicia a leitura; o gerenciador cria o job (BR3.4) e a página mostra o botão (BR1.1).
2. A pessoa clica e confirma (BR1.2); a página envia o pedido (BR1.3).
3. O gerenciador liga o sinal e responde (BR3.2).
4. A leitura não inicia mais arquivos (BR2.1); os em leitura terminam.
5. A leitura passa pelo ponto sem volta, recebe falso e não grava estatística (BR2.2, BR3.1).
6. O gerenciador apaga os parciais e os temporários do envio, não exporta, e o job vira cancelled, com o aviso na mensagem se algo sobrar (BR2.3).
7. A página mostra "Interrompido" e restaura o resultado anterior (BR4.1 a BR4.3).

## Fluxo: tarde demais

1. A leitura termina e chama o ponto sem volta (BR3.1).
2. Um pedido nesse momento recebe accepted falso (BR3.2).
3. O job conclui e a página mostra o resultado com o aviso (BR4.4).

## Fluxo: falhas

- O pedido não chega: aviso e nova tentativa manual (BR1.4).
- A leitura falha depois do pedido: cancelled, erro no log (BR3.3).
- Um parcial ou temporário não pode ser apagado: cancelled, com aviso do caminho que sobrou (BR2.3).
- A consulta de estado falha, o job falha na gravação ou o servidor não conhece mais o job: conforme BR4.6.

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
```

Texto: queued vai para running ou cancelling; running vai para cancelling, completed ou failed; cancelling só vai para cancelled.

## Relação entre entidades

```mermaid
erDiagram
  ProcessingJob {
    string job_id
    string status
    string phase
    bool stop_requested
  }
```

Texto: há uma única entidade, o ProcessingJob.

## Operações do gerenciador

A U1 entrega `start`, `request_stop`, `stop_requested`, `begin_commit` e `finish` (C2), mais `mark_running`, `update_progress` e `get` (BR3.5). `finish` recebe também `message`. A leitura recebe o `job_id` e duas funções: consultar a parada e passar pelo ponto sem volta. Sem elas (linha de comando), nada muda (BR4.5). O desvio `except TypeError` de `_extrair_notas`, que repete a leitura sem as funções de parada, é removido; os testes com leitura simulada usam a assinatura nova. A rota de status passa a devolver `kind` e `phase`.

## Tela

Na aba de notas: botão, diálogo (Continuar processando / Interromper), estados "Interrompendo" e "Interrompido", conforme as telas A, C, E e F. O status interno `cancelled` aparece sempre como "Interrompido". Os estados são anunciados em texto e o diálogo funciona pelo teclado. A cópia da página em Rust muda na U3.

## Fora desta parte

Dividendos, aviso na outra aba, recarga, reinício, encerramento e `POST /api/process` são da U2. O bloqueio atual de Reiniciar e Encerrar durante um processamento continua até lá.
