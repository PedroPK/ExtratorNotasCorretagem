# Perguntas sobre os rascunhos de tela

## Contexto

O [escopo aprovado](../scope-definition/scope-document.md) inclui um botão para interromper o processamento, e pede que Reiniciar e Encerrar também interrompam o que estiver em andamento, nas versões Python e Rust. As duas versões têm hoje a mesma tela, com as abas **Notas de corretagem** e **Extrato de dividendos**. O novo botão seguirá o visual e o idioma já usados nela.

## Q1. [Pessoa responsável pelo produto] Em quais abas o botão de interromper deve aparecer?

A aba de notas processa vários arquivos e pode demorar. A aba de dividendos processa uma imagem por vez.

A. Nas duas abas.
B. Apenas na aba Notas de corretagem.
X. Other (please specify)

[Answer]: A

## Q2. [Designer] Onde o botão de interromper deve ficar?

A. Ao lado do botão de processar, aparecendo só enquanto houver processamento em andamento.
B. No painel de status, junto da barra de progresso, aparecendo só enquanto houver processamento em andamento.
C. Na linha de botões de baixo, ao lado de Reiniciar e Encerrar, sempre visível e desativado quando não houver processamento.
X. Other (please specify)

[Answer]: A

## Q3. [Designer] O botão de interromper deve pedir confirmação?

Interromper descarta os resultados parciais, e isso não pode ser desfeito.

A. Não; interromper imediatamente ao clicar.
B. Sim; perguntar antes de interromper.
X. Other (please specify)

[Answer]: B

## Q4. [Designer] Reiniciar e Encerrar devem pedir confirmação quando houver um processamento em andamento?

Hoje a tela bloqueia essas duas ações durante o processamento. Com a mudança, elas passam a interrompê-lo.

A. Sim; avisar que o processamento será interrompido e perguntar antes de continuar.
B. Não; interromper e continuar imediatamente.
X. Other (please specify)

[Answer]: A

## Q5. [Pessoa responsável pelo produto] Depois de interromper, o que a tela deve mostrar?

Você pediu para manter os resultados anteriores. Hoje, ao iniciar um novo processamento, a tabela do resultado anterior sai da tela. Esta pergunta define se "manter" inclui a tabela.

A. Voltar a mostrar a tabela do resultado anterior, se houver, com o aviso de que o processamento foi interrompido.
B. Mostrar só o aviso de interrupção; os resultados anteriores continuam nos arquivos já gerados.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Resumo das respostas:

- O botão de interromper aparece nas abas Notas de corretagem e Extrato de dividendos.
- Ele fica ao lado do botão de processar e só aparece enquanto houver processamento em andamento.
- Interromper pede confirmação antes de agir.
- Reiniciar e Encerrar avisam que há um processamento em andamento e pedem confirmação antes de interrompê-lo.
- Depois da interrupção, a tabela do resultado anterior volta à tela, se houver, com o aviso de que o processamento foi interrompido.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
