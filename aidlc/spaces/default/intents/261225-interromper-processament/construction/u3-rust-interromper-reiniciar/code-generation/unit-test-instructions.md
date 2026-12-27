# Instruções de teste da U3

## Preparação

Rust estável (`cargo`). Para os testes de ponta a ponta, o `src/.venv` já preparado, com pytest e Playwright.

## Como rodar os testes desta parte

```bash
cargo test --manifest-path rust/Cargo.toml && src/.venv/lib/python3.13/site-packages/playwright/driver/node --test rust/tests/notes_tsv.test.js && cargo build --manifest-path rust/Cargo.toml --bin webapp && src/.venv/bin/python -m pytest tests/e2e/test_interrupt_rust_e2e.py
```

O `cargo test` roda todos os testes Rust porque a U3 altera o servidor e a leitura usados por eles. Os testes de ponta a ponta usam uma porta própria, que precisa estar livre.

## Metas de cobertura

Pelo menos 80% das linhas do código novo ou alterado. Em Rust ainda não há ferramenta de medição; ela é escolhida na etapa de CI.

## Simulações

Leitura simulada no lugar da leitura de PDF; barreiras para controlar a concorrência; reinício e encerramento substituídos nos testes Rust. Só o teste de ponta a ponta reinicia um servidor, que ele mesmo criou.

## Dados de teste

Arquivos temporários e PDFs mínimos gerados pelos testes. Nenhum PDF real nem senha.
