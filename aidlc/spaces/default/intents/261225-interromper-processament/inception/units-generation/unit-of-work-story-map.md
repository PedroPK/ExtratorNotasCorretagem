# Histórias por parte

Fontes: [partes](unit-of-work.md), [histórias](../user-stories/stories.md) (`stories`), [componentes](../domain-design/components.md) (`components`), [decisões](../domain-design/decisions.md) (`decisions`) e [requisitos](../requirements-analysis/requirements.md) (`requirements`).

| História | Unit ID | Directory | Reached through |
|---|---|---|---|
| US1.1 | U1; U3 | u1-interromper-notas-python; u3-rust-interromper-reiniciar | |
| US1.2 | U2; U3 | u2-python-restante; u3-rust-interromper-reiniciar | |
| US1.3 | U1; U3 | u1-interromper-notas-python; u3-rust-interromper-reiniciar | |
| US2.1 | U2; U3 | u2-python-restante; u3-rust-interromper-reiniciar | |
| US2.2 | U2; U3 | u2-python-restante; u3-rust-interromper-reiniciar | |
| US3.1 | U2; U3 | u2-python-restante; u3-rust-interromper-reiniciar | |
| US3.2 | U2; U3 | u2-python-restante; u3-rust-interromper-reiniciar | |
| US4.1 | U4; U3 | u4-rust-ocr-mac-linux; u3-rust-interromper-reiniciar | |
| US5.1 | U5 | u5-documentacao-entrega | existing: arquivos de configuração e scripts já no repositório, usados por quem mantém o projeto |
| US5.2 | U5 | u5-documentacao-entrega | existing: documentação e changelog do repositório e a página da aplicação |

A implementação dentro de cada parte segue a ordem: servidor, testes do servidor, página, testes da página. A US5.1 é a primeira tarefa feita na U5.
