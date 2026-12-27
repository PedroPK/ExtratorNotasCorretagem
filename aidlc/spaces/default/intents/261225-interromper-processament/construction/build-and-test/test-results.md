# Resultados (27/12/2026, Mac Intel, macOS 13.7)

| Verificação | Resultado |
|---|---|
| `cargo build --release` | sucesso |
| `pytest tests --cov=src` | 495 passaram, 0 falharam (3 avisos) |
| `diff-cover --ignore-whitespace` | 91% das linhas Python alteradas (489 linhas, 44 sem teste) |
| `diff-cover` sem `--ignore-whitespace` | 79%: conta como novas as linhas em que só o recuo mudou pelo Black |
| `cargo test` | 66 passaram, 0 falharam |
| `cargo llvm-cov` | 88,4% das linhas alteradas em `rust/src` (1382 de 1563); total 80,9% |
| `node --test` | 1 passou |
| `black --check` nos 19 arquivos Python alterados | sem diferenças |
| Ruff nos arquivos alterados | nenhum aviso novo em relação ao `main` (90 agora, 129 no `main`) |
| `cargo fmt` / `cargo clippy` | nenhum aviso novo; os que restam já existiam |

Medida Rust: linhas executáveis do relatório `lcov` cruzadas com as linhas alteradas em relação ao `main`, sem a cópia da biblioteca em `rust/vendor/`. `preparar_ocr.rs` (39 linhas) e `listing.rs` (7 linhas) não são exercitados.

## Ajustes feitos nesta etapa (decisão da pessoa responsável)

- Black aplicado a `src/webapp.py`, `src/extratorNotasCorretagem.py` e `tests/test_webapp.py`. A contagem de 93% anterior à formatação era das linhas realmente escritas.
- Regra `W503` retirada do `pyproject.toml`: ela impedia o Ruff de rodar.
- Oito linhas novas de `src/webapp.py` marcadas com `noqa` (padrão do FastAPI e tipos compatíveis com Python 3.8).
- `cargo-llvm-cov` instalado neste Mac.

## Onde o navegador foi real

Os testes de ponta a ponta rodaram em Chromium pelo Playwright.
