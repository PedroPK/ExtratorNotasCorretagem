# Perguntas sobre o desenho

## Contexto

Os [requisitos](../requirements-analysis/requirements.md) e as [telas](../refined-mockups/mockups.md) já definem o comportamento. Estas perguntas decidem como o código se organiza. A viabilidade das bibliotecas da Q2 ainda não foi verificada.

## Q1. Como organizar o controle dos processamentos?

A. Um único "gerenciador de processamentos" por versão, que guarda o estado, garante um por vez e faz a parada; notas e dividendos o usam. (sugerida: as regras ficam num lugar só)
B. Cada aba mantém o seu próprio controle.
X. Other (please specify)

[Answer]: A

## Q2. Como ler imagens de dividendos em Rust no Mac e no Linux?

A. Rodar dentro do Rust os mesmos modelos de leitura que a versão Python usa (RapidOCR). (sugerida: resultados mais parecidos com o Python, sem instalar nada à parte; o programa fica maior)
B. Usar o Tesseract instalado no computador. (mais simples no código; você precisa instalá-lo e os resultados podem diferir)
C. O Rust chama a versão Python para ler a imagem. (menos trabalho; a versão Rust passa a depender do Python)
X. Other (please specify)

[Answer]: A

## Q3. Como a versão Rust deve se reiniciar?

A. Com um processo auxiliar que espera a porta liberar e abre a nova instância, como a versão Python. (sugerida: mesmo comportamento nas duas e nos três sistemas)
B. O programa substitui o próprio processo. (mais curto no Mac e no Linux; no Windows exige outra solução)
X. Other (please specify)

[Answer]: B

## Q4. No Windows, como a versão Rust se reinicia?

O Windows não permite que um programa substitua o próprio processo, como a opção que você escolheu na Q3 faz no Mac e no Linux.

A. No Windows, abre um processo novo (pode ser um auxiliar) e encerra o atual; Mac e Linux substituem o processo. (sugerida: o botão funciona nos três sistemas)
B. No Windows, só encerra e avisa que é preciso abrir de novo. (o Reiniciar não reiniciaria nesse sistema, contrariando o requisito FR4.3)
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- **Controle:** um gerenciador de processamentos por versão, usado por notas e dividendos, garante um por vez e faz a parada.
- **Imagens em Rust no Mac e no Linux:** os mesmos modelos do RapidOCR da versão Python, rodando dentro do Rust (viabilidade a confirmar).
- **Reinício Rust:** substitui o próprio processo no Mac e no Linux; no Windows abre um processo novo e encerra o atual.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
