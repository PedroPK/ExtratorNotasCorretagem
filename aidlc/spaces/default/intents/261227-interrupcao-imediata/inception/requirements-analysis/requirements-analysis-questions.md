# Perguntas: interrupção imediata

Hoje o pedido de interrupção só é visto entre um arquivo e outro. A leitura de uma imagem, e a de um PDF na versão Rust, é uma chamada única que não dá para interromper por dentro.

## Q1. O que "interromper sem esperar" deve fazer com a leitura em andamento?

A. Parar de fato: a leitura roda em um processo separado, que é encerrado na hora e libera o computador. Mudança maior nas duas versões, e pode deixar o início de cada leitura um pouco mais lento (Recomendado)
B. Liberar só a tela: ela mostra "Interrompido" na hora e a leitura abandonada termina por trás, ainda usando o processador; o resultado é descartado. Mudança pequena
X. Other (please specify)

[Answer]: A

## Q2. Em quanto tempo, no máximo, a tela deve mostrar "Interrompido" depois do clique?

A. Até 1 segundo
B. Até 3 segundos (Recomendado)
C. Até 5 segundos
X. Other (please specify)

[Answer]: B

## Q3. Quanto a mais um processamento normal pode demorar por causa dessa mudança?

A. Até 2 segundos por processamento (Recomendado)
B. Até 5 segundos por processamento
C. Nada perceptível, mesmo que a interrupção fique menos completa
X. Other (please specify)

[Answer]: A
