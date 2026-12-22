# AI-DLC no Cursor e no VS Code

O AI-DLC não permite Cursor e GitHub Copilot no mesmo diretório de trabalho. Os dois gerenciam o `AGENTS.md`, e o instalador recusa a coexistência.

Por isso este repositório separa o harness da implementação:

| Branch | Para quê |
| --- | --- |
| `main` | Código, testes, docs e o registro compartilhado em `aidlc/`, sem harness |
| `aidlc/cursor` | Configuração do AI-DLC para o Cursor |
| `aidlc/vscode` | Configuração do AI-DLC para o VS Code com GitHub Copilot |
| `feature/<assunto>` | Uma implementação |

O workspace `aidlc/` (memória, intents, auditoria, base de conhecimento) entra no `main`. Os arquivos de harness ficam só nos branches `aidlc/cursor` e `aidlc/vscode`, e são aplicados no branch de feature enquanto a IDE estiver em uso.

## Começar uma implementação

No Cursor:

```powershell
.\scripts\aidlc-start-feature.ps1 -Name <assunto> -Ide cursor
```

No VS Code com Copilot:

```powershell
.\scripts\aidlc-start-feature.ps1 -Name <assunto> -Ide vscode
```

O script cria `feature/<assunto>` a partir do `main` e faz o merge do branch de configuração da IDE. Depois disso, recarregue a IDE se ela ainda não estiver vendo os hooks e as skills, e use `/aidlc`.

Se o branch de feature já existir:

```powershell
.\scripts\aidlc-apply-ide.ps1 -Ide cursor
```

## Abrir o PR para o `main`

O branch de feature, depois do merge da configuração, contém o harness. O PR para o `main` não pode levar esses arquivos.

```powershell
.\scripts\aidlc-prepare-pr.ps1
```

O script cria `feature/<assunto>-pr` a partir do `main`, traz o trabalho da feature e remove o harness. Abra o PR a partir desse branch `-pr`.

## Checklist de PR

- [ ] O PR sai de `feature/<assunto>-pr`, ou de um branch de feature que não contém harness.
- [ ] O PR para o `main` **não** inclui `.aidlc/`, `.github/agents/aidlc-*`, `.github/skills/aidlc*`, `.github/hooks/aidlc.json`, nem a árvore do AI-DLC em `.cursor/`.
- [ ] O PR para o `main` **pode** incluir `aidlc/`, código, testes e docs.
- [ ] `.cursor/rules/ship-implementation.mdc` continua no repositório: é regra do projeto, não do harness.
- [ ] Ninguém está no meio do mesmo intent do AI-DLC na outra IDE.

Não abra PR de `aidlc/cursor` ou `aidlc/vscode` para o `main`. Esses branches só configuram a IDE.

## Atualizar a configuração do AI-DLC

Quando o `main` avançar, atualize os branches de configuração:

```powershell
.\scripts\aidlc-update-config.ps1 -Ide cursor
.\scripts\aidlc-update-config.ps1 -Ide vscode
```

Depois reaplique a IDE no branch de feature em uso com `.\scripts\aidlc-apply-ide.ps1`.

## O que não fazer

- Não rode `aidlc config --harness cursor` no VS Code, nem `aidlc config --harness copilot` no Cursor, no mesmo diretório.
- Não faça merge comum de `aidlc/cursor` ou `aidlc/vscode` no `main`.
- Não apague `aidlc/` ao limpar harness. Essa pasta é o registro do trabalho.
- Não trabalhe o mesmo intent do AI-DLC nas duas IDEs ao mesmo tempo.

## Verificar a instalação

```powershell
aidlc doctor
```

No Cursor, o projeto precisa estar em um repositório git para os hooks rodarem. No VS Code, o workspace precisa estar confiável e `chat.useHooks` ligado.
