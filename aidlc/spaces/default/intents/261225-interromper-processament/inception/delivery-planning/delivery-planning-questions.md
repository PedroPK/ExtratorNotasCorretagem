# Perguntas: planejamento da entrega

Um **Bolt** é uma rodada de construção de um pedaço do trabalho, que termina em algo que funciona.

As partes: U1 (interromper notas em Python), U2 (restante em Python), U3 (Rust), U4 (leitura de imagem em Rust no Mac e no Linux) e U5 (documentação e entrega). Preencha a letra depois de cada `[Answer]:`.

## Q1. Em que ordem construir?

Em todas as opções a U1 vem primeiro (a fatia fina de ponta a ponta) e a U5 por último.

A. U1, U2, U3, U4, com um teste rápido da biblioteca de leitura de imagem (o maior risco) logo depois da U1 (sugerida). Para isso, registro que a U3 depende da U2 na divisão já aprovada

B. U1, U4, U2, U3: resolve o maior risco cedo, interrompendo o "Python primeiro"

C. U1, U2, U3, U4, sem teste antecipado da biblioteca

X. Other (please specify)

[Answer]: A

## Q2. Qual o tamanho de cada Bolt, e eles rodam em sequência?

A. Um Bolt por parte, um de cada vez (sugerida)

B. Agrupar: Python (U1 e U2), Rust (U3 e U4) e documentação (U5), um de cada vez

C. Um Bolt por parte, com os de Python e Rust em paralelo

X. Other (please specify)

[Answer]: A

## Q3. Se a leitura de imagem em Rust no Mac e no Linux não se mostrar viável, o que fazer?

A. Parar e decidir com você na hora, com o resultado do teste em mãos (sugerida)

B. Entregar o resto e deixar essa leitura fora, avisando na tela e no changelog

C. Segurar a entrega inteira até funcionar

X. Other (please specify)

[Answer]: A

## Q4. Como testar no Windows e no Linux, além do Mac?

A. Só pelos testes automáticos no GitHub (sugerida)

B. Pelos testes automáticos, e você também testa à mão em uma máquina Windows ou Linux

C. Só no Mac nesta entrega, registrando Windows e Linux como não verificados

X. Other (please specify)

[Answer]: B

## Q5. Na aba de dividendos, a versão Rust ordena a data como texto e a Python ordena como data. O que fazer?

A. Igualar a Rust à Python, na U3 (sugerida)

B. Deixar como está e registrar a diferença

X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- Ordem: U1, teste rápido da biblioteca de leitura de imagem, U2, U3, U4, U5.
- Registro na divisão aprovada que a U3 depende da U2.
- Um Bolt por parte, um de cada vez.
- Se a leitura de imagem em Rust não for viável, paro e decido com você.
- Windows e Linux: testes automáticos no GitHub, e você também testa à mão em uma máquina Windows ou Linux.
- A U3 iguala a ordenação por data dos dividendos à versão Python.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
