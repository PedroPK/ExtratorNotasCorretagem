# Barreiras de qualidade

Fontes: `build-and-test-summary.md`, `test-results.md`, `code-summary.md` e as práticas do time.

| Barreira | Critério | Onde |
|---|---|---|
| Testes | todos passam | quatro sistemas |
| Cobertura Python | 80% do código alterado | Linux |
| Cobertura Rust | 80% do código alterado | Linux |
| Black | arquivos Python alterados sem diferenças | Linux |
| Ruff | nenhum aviso novo por arquivo e regra | Linux |
| cargo fmt | nenhuma diferença nova por arquivo | Linux |
| cargo clippy | nenhum aviso em linha alterada | Linux |

mypy e Bandit não bloqueiam, como decidido. A cobertura total é só informada.

## Ensaio local (27/12/2026, Mac Intel)

- `check_quality.py main`: nenhum problema.
- Testes em uma cópia só com o que entra no commit, com `CI=true`: 494 Python passaram; dos 4 de navegador em Rust, que falharam no ensaio por um ajuste de pasta, 3 passaram ao repetir e 1 estourou o prazo compilando do zero. A automação passou a compilar antes.
- Testes Rust na mesma cópia: 66 passaram.
- `diff-cover` com o relatório do `cargo llvm-cov`: 87% das linhas Rust alteradas.

## Mudanças de código desta etapa

- Retirado o `skipif` de `CI` dos testes de navegador (NFR4).
- `dividends.rs`: uma expressão regular passou a ser criada uma vez só (apontamento do clippy em linha alterada).
- Novos: `scripts/check_quality.py` e `tests/test_check_quality.py` (3 testes).
