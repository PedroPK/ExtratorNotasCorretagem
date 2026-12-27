# Perguntas sobre a divisão em partes

## Contexto

O [desenho](../domain-design/components.md) já define os componentes, e as [práticas](../practices-discovery/team-practices.md) pedem que a primeira parte seja uma fatia fina em Python. Cada parte passa pelo seu próprio desenho e código, com aprovações suas, então **mais partes significam mais aprovações**.

## Q1. Como dividir o trabalho?

A. Quatro partes: (1) interromper notas em Python, de ponta a ponta; (2) resto do Python: dividendos, Reiniciar/Encerrar, um por vez e recarregar; (3) Rust: interrupção e reinício; (4) Rust: leitura de imagens no Mac e no Linux. (sugerida: o risco maior, a leitura de imagens, fica isolado)
B. Duas partes: uma Python e uma Rust. (menos aprovações; a primeira deixa de ser uma fatia fina)
C. Partes menores, uma por história. (mais controle, muitas aprovações)
X. Other (please specify)

[Answer]: A

## Q2. Onde ficam a documentação, os screenshots, o changelog e a retirada da senha dos scripts?

A. Numa parte final própria, depois de tudo pronto. (sugerida: os screenshots mostram a tela pronta; a retirada da senha pode ser a primeira coisa dela)
B. Junto de cada parte.
X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- **Cinco partes:** (1) interromper notas em Python, de ponta a ponta; (2) resto do Python; (3) Rust: interrupção e reinício; (4) Rust: leitura de imagens no Mac e no Linux; (5) documentação, screenshots, changelog e retirada da senha.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
