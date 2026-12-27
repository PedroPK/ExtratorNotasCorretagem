# Resumo da iniciativa: interromper o processamento

Fontes: [intenção](../intent-capture/intent-statement.md) (`intent-statement`), [pessoas envolvidas](../intent-capture/stakeholder-map.md) (`stakeholder-map`), [viabilidade](../feasibility/feasibility-assessment.md) (`feasibility-assessment`), [restrições](../feasibility/constraint-register.md) (`constraint-register`), [escopo](../scope-definition/scope-document.md) (`scope-document`), [lista priorizada](../scope-definition/intent-backlog.md) (`intent-backlog`), [rascunhos de tela](../rough-mockups/wireframes.md) (`wireframes`) e [respostas desta etapa](approval-handoff-questions.md).

## Recomendação

**Seguir para o detalhamento.** O escopo está confirmado e não há impedimento conhecido. A viabilidade continua condicionada: ainda é preciso comprovar, por investigação e testes, que o processamento para de fato em cada versão.

## Problema e intenção

Quem processa notas de corretagem precisa hoje esperar o fim de um processamento para começar outro. Reiniciar e encerrar a aplicação também não garantem a interrupção do que está em andamento. A iniciativa permite interromper e recomeçar, nas versões Python e Rust.

## Valor e mercado

Não houve pesquisa de mercado: a iniciativa atende a um pedido direto sobre uma aplicação existente. O valor esperado é deixar de esperar por um processamento que a pessoa já não quer.

## Escopo

| Incluído | Fora |
|---|---|
| Botão para interromper, nas duas abas | Novas integrações externas |
| Reiniciar e Encerrar interrompem o processamento | Conta ou serviço de nuvem específico |
| Parciais descartados e resultados anteriores mantidos | Pausar e retomar do ponto interrompido |
| Testes que comprovem a interrupção | Guardar resultados parciais |
| Documentação com screenshots e changelog | |
| Funcionamento em Windows, Mac e Linux | |

**Ordem:** Python primeiro, Rust depois, na mesma entrega.

## Como vai funcionar

- O botão aparece ao lado do de processar, somente durante um processamento, e pede confirmação.
- Reiniciar e Encerrar avisam que há um processamento em andamento e pedem confirmação.
- Depois da interrupção, a tabela anterior volta à tela, se houver, com um aviso.

Os desenhos estão nos [rascunhos de tela](../rough-mockups/wireframes.md) e os caminhos de uso, nos [fluxos](../rough-mockups/user-flow.md).

## Riscos principais

A pessoa responsável decidiu seguir com os riscos registrados, para serem resolvidos nos requisitos e verificados por testes.

| Risco | Encaminhamento |
|---|---|
| A interrupção pode não ser imediata. | Definir um tempo máximo nos requisitos e medir nos testes. |
| Interromper durante a gravação pode afetar resultados. | Definir a proteção dos resultados e testar a interrupção nesse momento. |
| Não se sabe se a leitura de uma imagem de dividendos pode ser parada no meio. | Investigar no levantamento do código existente e decidir nos requisitos. |
| O reinício da versão Rust hoje não reinicia a aplicação de fato. | Decidir nos requisitos se esta entrega completa o reinício. |
| As versões podem se comportar de forma diferente entre os sistemas. | Testar cada ação, em cada versão, nos três sistemas. |

## Decisões que ficam para as próximas etapas

1. Tempo máximo para a interrupção.
2. Completar ou não o reinício da versão Rust.
3. Leitura de imagens de dividendos da versão Rust no Mac e no Linux.
4. O que mostrar se a página for recarregada durante um processamento.
5. Regra para processamentos nas duas abas ao mesmo tempo.
6. Demais pontos da [revisão dos rascunhos](../rough-mockups/reviews/review-01.md): estados da aba de dividendos, estado de todos os botões, o que volta com a tabela, termos usados na tela e destino dos resultados anteriores ao reiniciar ou encerrar.

## Pessoas e recursos

A pessoa que solicitou a funcionalidade decide escopo e prioridades. Não houve etapa de formação de equipe. Não há prazo definido nem restrição adicional de orçamento ou disponibilidade. Os testes usarão computadores ou máquinas virtuais com Windows, Mac e Linux a que essa pessoa tem acesso.

## Critérios de sucesso

- Interromper, reiniciar e encerrar são verificados separadamente, em cada versão, com um processamento em andamento.
- Depois da ação, o processamento interrompido não produz novos resultados.
- Os resultados que já existiam permanecem iguais.
- Depois de interromper, um novo processamento pode ser iniciado e concluído.
