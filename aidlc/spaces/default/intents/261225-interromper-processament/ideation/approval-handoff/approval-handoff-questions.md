# Perguntas para fechar a fase de ideação

## Contexto

A [intenção](../intent-capture/intent-statement.md), a [viabilidade](../feasibility/feasibility-assessment.md), o [escopo](../scope-definition/scope-document.md) e os [rascunhos de tela](../rough-mockups/wireframes.md) já foram aprovados. Estas perguntas confirmam o que falta para resumir a iniciativa e decidir se ela segue para o detalhamento.

Dois temas não viraram pergunta: a pesquisa de mercado e a formação de equipe, porque essas etapas não fizeram parte deste trabalho. Orçamento e disponibilidade também não, porque você já informou que não há restrição adicional ([viabilidade, Q4](../feasibility/feasibility-questions.md)).

## Q1. [Pessoa responsável pelo produto] A intenção e o escopo aprovados continuam corretos?

Resumo: botão de interromper, Reiniciar e Encerrar interrompendo o processamento, descarte dos parciais, resultados anteriores mantidos, testes, documentação com screenshots e changelog. Tudo em Python primeiro e em Rust depois, na mesma entrega.

A. Sim, continuam corretos.
B. Não; informar o que mudou.
X. Other (please specify)

[Answer]: A

## Q2. [Pessoa responsável pelo produto] Como tratar os riscos conhecidos ao seguir para o detalhamento?

Os principais são: a interrupção pode não ser imediata; interromper durante a gravação pode afetar resultados; não se sabe se a leitura de uma imagem de dividendos pode ser parada no meio; e o reinício da versão Rust hoje não reinicia a aplicação de fato.

A. Seguir, com cada risco registrado para ser resolvido nos requisitos e verificado por testes.
B. Investigar algum deles antes de seguir; informar qual.
X. Other (please specify)

[Answer]: A

## Q3. [Pessoa responsável pelo produto] Em quais sistemas será possível testar a entrega?

O escopo pede funcionamento em Windows, Mac e Linux. Esta resposta define o que poderá ser declarado como testado.

A. Nos três, em computadores ou máquinas virtuais a que você tem acesso.
B. Só no Mac; Windows e Linux seriam verificados por testes automáticos no GitHub, se for viável.
C. Só no Mac; Windows e Linux ficariam registrados como não testados.
X. Other (please specify)

[Answer]: A

## Q4. [Pessoa responsável pelo produto] Os rascunhos de tela representam o que você espera, mesmo com os seis pontos da revisão ainda em aberto?

Os pontos estão na [revisão dos rascunhos](../rough-mockups/reviews/review-01.md). Os dois maiores são a aba de dividendos, pouco desenhada, e a falta de regra para processamentos nas duas abas ao mesmo tempo.

A. Sim; resolver os seis pontos nos requisitos e nas telas detalhadas.
B. Não; ajustar os rascunhos antes de seguir.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

Resumo das respostas:

- A intenção e o escopo aprovados continuam corretos, com Python primeiro e Rust depois.
- O trabalho segue com os riscos conhecidos registrados, para serem resolvidos nos requisitos e verificados por testes.
- A entrega será testada em Windows, Mac e Linux, em computadores ou máquinas virtuais a que você tem acesso.
- Os rascunhos de tela representam o esperado, e os seis pontos da revisão serão resolvidos nos requisitos e nas telas detalhadas.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
