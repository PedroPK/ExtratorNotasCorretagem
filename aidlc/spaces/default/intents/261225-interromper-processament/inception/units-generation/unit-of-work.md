# Partes de trabalho

Fontes: [componentes](../domain-design/components.md) (`components`), [decisões](../domain-design/decisions.md) (`decisions`), [requisitos](../requirements-analysis/requirements.md) (`requirements`), [histórias](../user-stories/stories.md) (`stories`), [telas](../refined-mockups/mockups.md) e [interação](../refined-mockups/interaction-spec.md), e [respostas](units-generation-questions.md).

## Resumo

| Unit ID | Directory | Tipo | Tamanho |
|---|---|---|---|
| U1 | u1-interromper-notas-python | service | M |
| U2 | u2-python-restante | service | L |
| U3 | u3-rust-interromper-reiniciar | service | L |
| U4 | u4-rust-ocr-mac-linux | library | XL |
| U5 | u5-documentacao-entrega | packaging | S |

As partes de serviço vão dentro da própria aplicação local; a U4 é usada pela U3 no mesmo programa.

## U1. u1-interromper-notas-python

- **Responsabilidades**: em Python, o gerenciador de processamentos para notas, a parada nos modos sequencial e paralelo, o botão Interromper, a confirmação, os estados "Interrompendo" e "Interrompido", a tabela anterior que volta e os testes que provam a parada. Telas A, C, E e F das [telas](../refined-mockups/mockups.md), na aba de notas.
- **Fronteira**: `src/webapp.py`, `src/orchestration.py`, `src/extratorNotasCorretagem.py` e testes.
- **Notas**: não gravar estatística nem deixar parciais quando parado (a leitura é quem grava hoje); definir sob o mesmo lock do sinal o ponto em que a parada deixa de valer; decidir o que fazer com `POST /api/process`.

## U2. u2-python-restante

- **Responsabilidades**: dividendos como processamento com resultado no servidor; um por vez entre abas; aviso na outra aba (Tela B); recuperar ao recarregar; Reiniciar e Encerrar com confirmação (Tela D), recusando novos inícios a partir do pedido; correção da porta; `POST /api/process` sob "um processamento por vez".
- **Fronteira**: `src/webapp.py` e testes.
- **Notas**: decidir como uma janela parada descobre um processamento iniciado em outra antes de agir.

## U3. u3-rust-interromper-reiniciar

- **Responsabilidades**: em Rust, tudo o que a U1 e a U2 fazem (exceto a leitura de imagem no Mac e Linux), e o reinício real (substituir o processo no Mac e Linux, processo novo no Windows), inclusive Telas A a F na página Rust.
- **Fronteira**: `rust/src/`, `rust/assets/notes.html`, `rust/tests/`.
- **Notas**: trazer o `main` (biblioteca `zip` 9) antes de começar e conferir a compilação.

## U4. u4-rust-ocr-mac-linux

- **Responsabilidades**: leitura de imagens de dividendos em Rust no Mac e no Linux com os modelos do RapidOCR; falha distinta de imagem sem lançamentos; resultados iguais aos do Python nas duas imagens de exemplo.
- **Fronteira**: `rust/src/ocr.rs`, `rust/Cargo.toml`, testes.
- **Notas**: a viabilidade da biblioteca não foi verificada; é o maior risco.

## U5. u5-documentacao-entrega

- **Responsabilidades**: retirar a senha dos três scripts e garantir `pdf.password` vazio; `CHANGELOG.md`, `README.md`, `docs/QUICKSTART.md`, screenshots (ajustando o modo demo para permitir interromper) e tag.
- **Fronteira**: `src/validations/`, `resouces/application.properties`, documentação, `tests/e2e/`.
