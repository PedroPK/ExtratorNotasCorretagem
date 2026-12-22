# Extrator Notas Corretagem

Este repositório usa AI-DLC com configuração separada por IDE, porque Cursor e GitHub Copilot não podem compartilhar o mesmo `AGENTS.md`.

- Configuração do Cursor: `aidlc/cursor`
- Configuração do VS Code/Copilot: `aidlc/vscode`
- Implementação: `feature/<assunto>` a partir do `main`, com o harness da IDE aplicado
- O `main` guarda código, docs e o registro `aidlc/`, sem harness

Antes de começar uma implementação ou abrir PR, leia `docs/AIDLC_BRANCHES.md` e use os scripts de lá.
