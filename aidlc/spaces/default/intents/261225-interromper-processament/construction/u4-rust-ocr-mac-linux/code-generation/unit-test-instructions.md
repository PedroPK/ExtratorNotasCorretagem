# Instruções de teste da U4

## Preparação

Rust 1.92 ou mais novo (`cargo`). No Mac e no Linux, rodar uma vez, com internet:

```bash
cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr
```

## Como rodar os testes desta parte

```bash
cargo test --manifest-path rust/Cargo.toml
```

Roda todos os testes Rust porque a U4 muda as dependências e a leitura de imagem usada pelo servidor. Sem a preparação, os testes das imagens falham com a instrução; não são pulados.

## Metas de cobertura

Pelo menos 80% das linhas do código novo ou alterado. Em Rust ainda não há ferramenta de medição; ela é escolhida na etapa de CI. A cópia da biblioteca não conta como código nosso.

## Simulações

Arquivos locais pequenos no lugar do download; pasta temporária pela variável `EXTRATOR_OCR_DIR`. As duas imagens são lidas pelo motor de verdade.

## Dados de teste

`image 01.png` e `image 02.png`, já versionadas em `resouces/inputNotasCorretagem/img/`. O resultado esperado do Python fica escrito no próprio teste.
