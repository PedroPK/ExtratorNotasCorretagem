# Perguntas: desenho detalhado de interromper notas em Python

Preencha a letra depois de cada `[Answer]:`.

## Q1. O que registrar de um processamento interrompido nas estatísticas?

A. Nada: nenhum arquivo de estatísticas; só o log registra a interrupção (sugerida)

B. Gravar o arquivo marcado como interrompido, mas não mostrá-lo no painel

X. Other (please specify)

[Answer]: A

## Q2. Se não for possível apagar um arquivo parcial ou temporário, o que a tela mostra?

A. "Interrompido", com um aviso dizendo o caminho que sobrou (sugerida)

B. "Falha", em vez de "Interrompido"

X. Other (please specify)

[Answer]: A

## Q3. Se a leitura der erro depois de você pedir a interrupção, o que vale?

A. "Interrompido"; o erro fica no log (sugerida)

B. Mostrar o erro como falha

X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- Um processamento interrompido não grava nenhum arquivo de estatísticas; só o log registra.
- Se não for possível apagar um parcial ou temporário, a tela mostra "Interrompido" com um aviso do caminho que sobrou.
- Se a leitura der erro depois do pedido de interrupção, vale "Interrompido" e o erro fica no log.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
