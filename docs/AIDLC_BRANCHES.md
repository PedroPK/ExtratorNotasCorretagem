# Branches do AI-DLC: Cursor e VS Code

O AI-DLC não permite Cursor e GitHub Copilot no mesmo diretório de trabalho. Os dois gerenciam o `AGENTS.md`, e o instalador recusa a coexistência.

Por isso este repositório usa branches separados:

| Branch | Para quê | Harness |
| --- | --- | --- |
| `main` | Código, testes, docs e o registro compartilhado em `aidlc/` | Nenhum |
| `harness/vscode` | Trabalho no VS Code com GitHub Copilot | Copilot (`.aidlc/`, `.github/`) |
| `harness/cursor` | Trabalho no Cursor | Cursor (`.cursor/`) |

O workspace `aidlc/` (memória, intents, auditoria, base de conhecimento) é compartilhado e entra no `main`. Os arquivos de harness ficam só no branch da IDE.

## Em qual branch trabalhar

- No Cursor, use `harness/cursor`.
- No VS Code com Copilot, use `harness/vscode`.
- Não rode o mesmo trabalho do AI-DLC nas duas IDEs ao mesmo tempo. Os dois escrevem em `aidlc/` e isso gera conflito de estado.

Para continuar um trabalho começado na outra IDE, primeiro leve o `aidlc/` para o `main` e depois atualize o branch da IDE atual a partir do `main`.

## Regra de merge

Um `git merge` comum mistura os harnesses e quebra a instalação. O Git também pode marcar conflito de rename/delete nos arquivos do harness. Use os scripts: eles resolvem esses conflitos mantendo o harness da IDE e o código do outro lado.

### Depois de uma implementação, levar o trabalho ao `main`

No branch da IDE em que o trabalho foi feito:

```powershell
.\scripts\aidlc-merge-to-main.ps1
```

O script:

1. Confere se você está em `harness/cursor` ou `harness/vscode`.
2. Faz o merge desse branch no `main`.
3. Tira do `main` os arquivos de harness da IDE.
4. Mantém no `main` o código, os docs e o `aidlc/`.

Revise o resultado e faça o commit do merge no `main`.

### Atualizar o outro branch de IDE a partir do `main`

No branch da outra IDE:

```powershell
.\scripts\aidlc-update-from-main.ps1
```

O script faz o merge do `main` e devolve os arquivos de harness daquela IDE.

## Checklist de PR

Antes de abrir ou aceitar um PR para o `main`:

- [ ] O PR sai de um branch de feature criado a partir de `harness/cursor` ou `harness/vscode`, ou o merge para o `main` foi feito com `.\scripts\aidlc-merge-to-main.ps1`.
- [ ] O PR para o `main` **não** inclui `.aidlc/`, `.github/agents/aidlc-*`, `.github/skills/aidlc*`, `.github/hooks/aidlc.json`, nem a árvore do AI-DLC em `.cursor/`.
- [ ] O PR para o `main` **pode** incluir `aidlc/`, código, testes e docs.
- [ ] `.cursor/rules/ship-implementation.mdc` continua no repositório: é regra do projeto, não do harness.
- [ ] Ninguém está no meio do mesmo intent do AI-DLC na outra IDE.

PRs entre branches de harness (`harness/cursor` ↔ `harness/vscode`) não devem ser feitos. O ponto de encontro é o `main`.

## O que não fazer

- Não rode `aidlc config --harness cursor` no branch do VS Code, nem `aidlc config --harness copilot` no branch do Cursor.
- Não faça `git merge main` direto em um branch de IDE, nem `git merge harness/cursor` direto no `main`, sem os scripts.
- Não apague `aidlc/` ao limpar harness. Essa pasta é o registro do trabalho.

## Verificar a instalação

```powershell
# no branch da IDE
aidlc doctor
```

No Cursor, o projeto precisa estar em um repositório git para os hooks rodarem. No VS Code, o workspace precisa estar confiável e `chat.useHooks` ligado.
