# Testes de integração

Baseado nos `unit-test-instructions.md` e `code-summary.md` das cinco partes. As fronteiras entre as partes são cobertas pelas mesmas suítes:

```bash
src/.venv/bin/python -m pytest tests --cov=src --cov-report=xml
src/.venv/bin/diff-cover coverage.xml --compare-branch=main --ignore-whitespace --fail-under=80
cargo llvm-cov --manifest-path rust/Cargo.toml
src/.venv/lib/python3.13/site-packages/playwright/driver/node --test rust/tests/notes_tsv.test.js
```

- Página e servidor (Python e Rust): `tests/e2e/`, em Chromium pelo Playwright, incluindo reinício real do servidor Rust.
- Rotas e gerenciador de processamento: `tests/test_interrupt_webapp.py`, `tests/test_system_routes.py`, `rust/tests/interrupt_web.rs`, `rust/tests/system_routes.rs`.
- Leitura de imagem com o motor de verdade: `rust/tests/ocr_images.rs`.

`--ignore-whitespace` deixa de fora da conta as linhas em que só o recuo mudou pela formatação.
