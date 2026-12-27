# Como preparar e compilar

Baseado nos `code-generation-plan.md`, `code-summary.md` e `unit-test-instructions.md` das cinco partes.

## Dependências

- Python 3.13: `python3.13 -m venv src/.venv` e `src/.venv/bin/pip install --prefer-binary -r resouces/requirements.txt playwright==1.59.0 diff-cover black ruff` (o `playwright` 1.59.0 é o que há pronto para este Mac); depois `src/.venv/bin/playwright install chromium`.
- Rust 1.92 ou mais novo, pelo `rustup`.
- Para medir a cobertura em Rust: `rustup component add llvm-tools-preview` e `cargo install cargo-llvm-cov --locked`.

## Ambiente

- Portas 8010 (Python) e as dos testes de ponta a ponta livres.
- Mac e Linux, uma vez: `cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr` (usa a internet; grava em `rust/ocr-assets/`).
- `pdf.password` fica vazio no repositório.

## Compilar e conferir

```bash
cargo build --release --manifest-path rust/Cargo.toml
src/.venv/bin/black --check <arquivos Python alterados>
src/.venv/bin/ruff check <arquivos Python alterados>
cargo fmt --manifest-path rust/Cargo.toml --check
cargo clippy --manifest-path rust/Cargo.toml --all-targets
```

Ruff, `cargo fmt` e `cargo clippy` ainda mostram avisos que já existiam no `main`; o critério aqui é não haver aviso novo.

## Problemas comuns

- Teste de ponta a ponta recusa começar: a porta está ocupada.
- Teste de imagem em Rust falha: rodar `preparar_ocr`.
- Os testes regravam `docs/img/` e criam arquivos em `resouces/output/`.
