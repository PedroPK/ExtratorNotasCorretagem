# Teste rápido da biblioteca de leitura de imagem (26/12/2026)

**Resultado: viável, com uma ressalva neste Mac Intel.**

## O que foi testado

- Mac Intel (x86_64), macOS 13.7, Rust 1.99.1.
- Biblioteca `rapidocr-core` 0.3.1 (Apache-2.0), sem as funções padrão e com `load-dynamic`.
- ONNX Runtime 1.23.2 (o `libonnxruntime` do pacote Python instalado em `src/.venv`).
- Os mesmos modelos do pacote Python `rapidocr` (PP-OCRv6 small para detecção e reconhecimento).
- Imagens `resouces/inputNotasCorretagem/img/image 01.png` e `image 02.png`.

## Resultado

- As duas imagens foram lidas: 50 linhas em Rust e 50 em Python, com o mesmo texto. A única diferença é a posição de um `$` isolado.
- A função de dividendos do Python produziu linhas iguais a partir dos dois textos (5 e 4 linhas).

## Ressalva

- A versão publicada da biblioteca exige ONNX Runtime 1.24 (`api-24`) e recusa o 1.23.2.
- O 1.23.2 é o último pacote Python para Mac Intel.
- O teste passou com uma cópia local da biblioteca, retirando `"api-24"` da dependência `ort` no `Cargo.toml` dela. Nenhum código foi alterado.
- A decidir na U4: manter essa cópia ajustada no repositório, usar outra forma de obter um ONNX Runtime 1.24 no Mac Intel, ou não dar suporte a Mac Intel.

## Outros pontos para a U4

- A biblioteca pede um arquivo de dicionário. Ele foi gerado a partir do metadado `character` do modelo de reconhecimento.
- A biblioteca pode baixar os modelos sozinha, de `modelscope.cn`. O teste não usou o download. A U4 precisa definir a origem dos modelos e conferir o hash (ADR-004).
- Não testado: Linux, Mac Apple Silicon e Windows.
