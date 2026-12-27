# Perguntas sobre as telas detalhadas

## Contexto

As [histórias](../user-stories/stories.md) foram aprovadas com pontos da revisão em aberto. Estas perguntas fecham o que as telas precisam mostrar. O restante segue os [rascunhos de tela](../../ideation/rough-mockups/wireframes.md) já aprovados e o visual atual da página.

## Q1. Depois de parar, que termo a tela usa?

Hoje aparecem os dois: "Cancelado" e "interrompido".

A. "Interrompido", em todos os textos, igual ao nome do botão. (sugerida)
B. "Cancelado".
X. Other (please specify)

[Answer]: A

## Q2. Com um processamento em andamento, o que a outra aba mostra?

A. O aviso "Há um processamento em andamento na outra aba", com o botão de processar desativado e o botão de interromper também ali. (sugerida: dá para parar de qualquer aba)
B. Só o aviso e o botão de processar desativado; para interromper, volte à aba que iniciou.
X. Other (please specify)

[Answer]: A

## Q3. Ao recarregar a página durante a leitura de uma imagem de dividendos, o que acontece?

Hoje a imagem é lida dentro do próprio pedido da página, então o resultado se perde ao recarregar. Para as notas isso já não acontece.

A. Igual às notas: a página volta a mostrar o andamento, o botão de interromper e, ao terminar, o resultado. (sugerida: cumpre "um processamento por vez" sem perder o resultado; exige guardá-lo no servidor)
B. Só o andamento e o botão de interromper; o resultado se perde e é preciso enviar a imagem de novo. (menos trabalho)
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- **Termo:** "Interrompido" em todos os textos.
- **Outra aba:** aviso de processamento em andamento, processar desativado e botão de interromper também ali.
- **Recarregar durante dividendos:** a página volta a mostrar andamento, botão de interromper e, ao terminar, o resultado.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
