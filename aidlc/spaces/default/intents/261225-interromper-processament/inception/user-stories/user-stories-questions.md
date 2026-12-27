# Perguntas sobre as histórias de usuário

## Contexto

Os [requisitos](../requirements-analysis/requirements.md) foram aprovados com pontos da revisão em aberto. Estas perguntas fecham o que os critérios de aceite precisam dizer. Há uma só persona: quem processa notas e extratos no próprio computador.

## Q1. Como dividir as histórias?

A. Por fluxo (interromper, reiniciar e encerrar, recarregar), com os mesmos critérios para Python e Rust e a indicação de que as duas são verificadas. (sugerida: menos repetição)
B. Uma história separada para Python e outra para Rust em cada fluxo.
X. Other (please specify)

[Answer]: A

## Q2. Se a confirmação chegar quando a planilha já está sendo gravada, o que a tela mostra?

A. O resultado concluído, com o aviso "O processamento terminou antes de ser interrompido". Reiniciar ou Encerrar, se já confirmados, seguem em seguida. (sugerida)
B. O resultado concluído, sem aviso. Reiniciar ou Encerrar não seguem; é preciso pedir de novo.
X. Other (please specify)

[Answer]:  A

## Q3. Depois de recarregar a página (ou abri-la em outra janela), o que aparece quando o processamento termina ou é interrompido?

A. O resultado ou o aviso de interrupção. A tabela anterior não volta, porque a página nova não a tem; a planilha já gravada continua para baixar. (sugerida: mais simples)
B. A tabela anterior também volta, guardada pelo servidor. (mais trabalho)
X. Other (please specify)

[Answer]: A

## Q4. Como saber se a leitura de imagens em Rust no Mac e no Linux está certa?

Há duas imagens de exemplo em `resouces/inputNotasCorretagem/img/`.

A. Os lançamentos (datas, ativos e valores) extraídos dessas imagens são iguais aos da versão Python. (sugerida: usa o que já funciona como referência)
B. Iguais aos da versão Rust no Windows.
C. Basta extrair algum lançamento; você confere à mão.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- **Divisão:** uma história por fluxo, com os mesmos critérios para Python e Rust, verificados nas duas versões.
- **Gravação em andamento:** mostra o resultado concluído com o aviso "O processamento terminou antes de ser interrompido"; Reiniciar ou Encerrar já confirmados seguem em seguida.
- **Página recarregada:** mostra o resultado ou o aviso de interrupção; a tabela anterior não volta, e a planilha gravada continua para baixar.
- **Imagens em Rust no Mac e no Linux:** os lançamentos das duas imagens de exemplo são iguais aos da versão Python.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
