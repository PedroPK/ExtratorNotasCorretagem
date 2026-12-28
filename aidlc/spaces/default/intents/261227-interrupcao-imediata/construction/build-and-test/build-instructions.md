# Instruções de build

## Preparação

- Python 3.13 no ambiente `src/.venv`, com `resouces/requirements.txt`, `playwright==1.59.0`, `diff-cover`, `black==26.12.0` e `ruff==0.17.8`; Chromium instalado por `playwright install chromium`.
- Rust estável com `rustfmt`, `clippy` e `cargo-llvm-cov` 0.9.4.
- Leitura de imagem em Rust no Mac e no Linux: `cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr`.
- Porta 8010 livre para os testes de navegador.

## Build

```bash
cargo build --manifest-path rust/Cargo.toml --bin webapp
```

A parte em Python não tem etapa de compilação.

## Testes

```bash
python -m pytest tests --cov=src --cov-report=xml
cargo llvm-cov --manifest-path rust/Cargo.toml --ignore-filename-regex 'vendor/' --lcov --output-path rust.lcov
node --test rust/tests/notes_tsv.test.js
diff-cover coverage.xml --compare-branch=origin/main --ignore-whitespace --fail-under=80
diff-cover rust.lcov --compare-branch=origin/main --ignore-whitespace --fail-under=80
python scripts/check_quality.py origin/main
```

## Problemas comuns

- Os testes de navegador regravam os screenshots de `docs/img/`: guarde a pasta antes e devolva depois.
- Sem `node` no PATH, use o que vem com o Playwright (`playwright/driver/node`).
