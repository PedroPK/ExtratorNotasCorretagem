# Resultados dos testes

Ambiente: Mac Intel, Python 3.13.13. Executado em 28/12/2026.

| Comando | Saída | Resultado |
| --- | --- | --- |
| `cargo build --bin webapp` | 0 | ok, com um aviso em `src/dashboard.rs:46` (arquivo não alterado) |
| `pytest tests` (inclui navegador Chromium) | 0 | 512 passaram, 3 avisos |
| `cargo llvm-cov` | 0 | 73 passaram, 0 falharam, 1 ignorado de propósito |
| `node --test rust/tests/notes_tsv.test.js` | 0 | 1 passou |
| `diff-cover` Python | 0 | 93% (262 linhas, 16 sem cobertura) |
| `diff-cover` Rust | 0 | 93% (316 linhas, 21 sem cobertura) |
| `check_quality.py origin/main` | 0 | nenhum problema no código alterado |

A cobertura incluiu os arquivos ainda não rastreados (`--include-untracked`). Os screenshots de `docs/img/` regravados pelos testes foram devolvidos ao estado anterior. Não sobrou processo de teste rodando.

## Metas

A matriz está em `build-and-test-summary.md`. Nenhum comando falhou.

- **NFR2 (Not Met), falha aceita:** causa: o leitor de imagem é encerrado na interrupção e o OCR é carregado de novo. Correção possível: manter um segundo leitor carregado (custa memória). A pessoa responsável aprovou o código sabendo disso (aprovação da geração de código).
- **NFR4 (Unverified):** não há correção de código a fazer; falta rodar os testes no GitHub.

Decisão na etapa (28/12/2026): **Accept failure** para NFR2 e NFR4.
