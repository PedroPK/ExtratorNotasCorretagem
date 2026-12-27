# Perguntas do desenho funcional: leitura de imagens em Rust no Mac e no Linux

A leitura funcionou no teste rápido (`spike-rapidocr.md`). Restam duas decisões.

## Q1. Como fica o Mac com processador Intel?

A biblioteca pede a versão 1.24 do ONNX Runtime (o programa que executa os modelos). A Microsoft não publica a 1.24 pronta para Mac Intel. A última pronta é a 1.23.2.

A. Guardar no repositório uma cópia da biblioteca com essa exigência retirada. Funcionou no teste neste Mac; a cópia passa a ser mantida por nós. (sugerida)

B. Cada pessoa com Mac Intel instala a biblioteca oficial e compila o ONNX Runtime na própria máquina (Homebrew). Sem cópia no projeto, mas a instalação é demorada e não foi testada.

C. Não dar suporte a Mac Intel. A tela informa o motivo. Você não conseguiria usar nem testar neste computador.

X. Other (please specify)

[Answer]: A

## Q2. Como a versão Rust obtém os modelos de leitura e o ONNX Runtime?

São cerca de 31 MB de modelos, mais o ONNX Runtime. Em todas as opções o programa confere o hash do que foi baixado.

A. Um comando de preparação, rodado uma vez, baixa tudo de origens oficiais. Sem ele, a tela explica o que rodar. (sugerida)

B. O programa baixa sozinho na primeira vez que uma imagem for lida.

C. Os modelos ficam guardados no próprio repositório; só o ONNX Runtime é baixado.

X. Other (please specify)

[Answer]: A
