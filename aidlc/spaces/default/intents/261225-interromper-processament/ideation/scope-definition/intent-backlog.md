# Lista priorizada de trabalho

Fontes: [escopo](scope-document.md), [intenção aprovada](../intent-capture/intent-statement.md) (`intent-statement`), [avaliação de viabilidade](../feasibility/feasibility-assessment.md) (`feasibility-assessment`) e [registro de restrições](../feasibility/constraint-register.md) (`constraint-register`).

## Critério de priorização

Foi usado o método MoSCoW, que separa o indispensável do desejável. Todos os itens são **Must Have** (indispensáveis), porque a pessoa responsável pelo produto confirmou que tudo o que foi pedido continua na entrega. Por isso, o que organiza o trabalho é a ordem: primeiro Python, depois Rust e, dentro de cada versão, as dependências entre os itens.

## Itens

| Ordem | Item | Capacidades do escopo | Prioridade | Depende de |
|---|---|---|---|---|
| 1 | Python: interromper o processamento pelo novo botão, descartar os parciais, manter os anteriores e poder começar outro | S1, S2, S5, S6 | Must Have | Nenhum |
| 2 | Python: reiniciar e encerrar interrompem o processamento | S3, S4, S5, S6 | Must Have | 1 |
| 3 | Rust: interromper o processamento pelo novo botão, descartar os parciais, manter os anteriores e poder começar outro | S1, S2, S5, S6 | Must Have | Ordem escolhida: após 1 e 2 |
| 4 | Rust: reiniciar e encerrar interrompem o processamento | S3, S4, S5, S6 | Must Have | 3 |
| 5 | Documentação, screenshots e changelog das duas versões | S7 | Must Have | 1 a 4 |

O funcionamento em Windows, Mac e Linux (S8) vale para os itens 1 a 4. Os testes fazem parte de cada item, não de uma etapa separada no fim.

## Menor parte que já entrega valor

O item 1 já permite, na versão Python, interromper e recomeçar. Ele serve como primeiro ponto de validação, mas não substitui a entrega completa.

## Itens não incluídos agora

Nenhum item do pedido foi adiado.

## Riscos que afetam a ordem

- **Interrupção que não é imediata:** a avaliação de viabilidade aponta que pedir a interrupção pode não parar toda a atividade na hora. O item 1 verifica isso primeiro na versão Python.
- **Reinício na versão Rust:** pode exigir mais trabalho no item 4, conforme a decisão a tomar na etapa de requisitos.
- **Ambientes de teste:** a falta de acesso a algum dos três sistemas pode limitar a validação dos itens 1 a 4.
