# Registro da entrega

Respostas: Q1 = A (commit, push, pull request e testes, sem merge); Q2 = B (tags `v1.10.0` e `v1.9.0` depois do merge).

| Passo (28/12/2026) | Resultado |
| --- | --- |
| Commits em `feature/interrupcao-imediata` (código e registro do AI-DLC) | feitos |
| Push e pull request | https://github.com/PedroPK/ExtratorNotasCorretagem/pull/38 |
| Testes no GitHub (execução 52281883896) | todos passaram |
| Merge no `main` | não feito |
| Tags | não criadas; dependem do merge |

## Como desfazer

Antes do merge: fechar o pull request. Depois do merge: reverter o merge com `git revert -m 1 <commit do merge>` em um pull request novo, sem push forçado, e reiniciar a aplicação.

Não há banco de dados nem migração.
