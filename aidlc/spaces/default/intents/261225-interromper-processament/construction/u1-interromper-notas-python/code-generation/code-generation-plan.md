# Plano de código: interromper a leitura de notas em Python (U1)

## Summary

- Builds: interrupção de ponta a ponta da leitura de notas em Python, do botão à prova de que parou
- Touches: src/processing_jobs.py (novo), src/webapp.py, src/orchestration.py, src/extratorNotasCorretagem.py, tests/
- Tests: cerca de 24 testes: unidade do gerenciador e da leitura, rotas e 3 de ponta a ponta na página

Histórias: US1.1 e US1.3 (notas). Regras: `functional-design/rules.md`. Contratos: C1 e C2.

Ordem (test-after): cada camada é implementada e em seguida testada. Não há camada de banco de dados.

## Passos

- [x] Step 1: Preparar o ambiente: instalar em `src/.venv` o conteúdo de `resouces/requirements.txt`, mais `diff-cover`, `pytest-timeout`, `playwright` e o navegador Chromium do Playwright; rodar os testes atuais antes de mudar qualquer código e anotar o resultado. Se algum pacote não instalar neste Python, parar e avisar. (US1.1)
- [x] Step 2: Criar `src/processing_jobs.py`: o gerenciador com `start`, `mark_running`, `update_progress`, `get`, `request_stop`, `stop_requested`, `begin_commit` e `finish`, um lock só, um job ativo por vez; campos `job_id`, `kind`, `status`, `phase`, `cancel_requested`, `message`, `started_at`, progresso, `current_file`, `workers`, `active_files`, `worker_states`, `result` e `error`. Regras BR3.1 a BR3.5.
- [x] Step 3: Escrever e rodar `tests/test_processing_jobs.py` (8 testes: um por vez, respostas por estado, ponto sem volta idempotente, falha depois do pedido vira `cancelled`, sem volta de `cancelling`).
- [x] Step 4: Na leitura (`src/extratorNotasCorretagem.py` e `src/orchestration.py`): receber a função `begin_commit` e chamá-la antes de gravar estatística, no caminho normal e no de erro; quando parada, não gravar estatística nem exportar; no paralelo, entregar um arquivo só quando um worker ficar livre. Sem as funções (linha de comando), nada muda. Regras BR2.1, BR2.2, BR4.5.
- [x] Step 5: Escrever e rodar `tests/test_interrupt_extraction.py` (6 testes com barreiras, eventos e `processar_pdf` simulado: nenhum arquivo novo no sequencial e no paralelo, sem estatística quando parado, estatística mantida sem parada).
- [x] Step 6: Em `src/webapp.py` (servidor): usar o gerenciador nas rotas de notas; recusar segundo início com 409; `cancel` devolve `accepted`; status devolve `kind` e `phase`; chamar `begin_commit` antes de exportar e antes de concluir; apagar a pasta de parciais do job e a temporária antes de `finish`, com aviso do caminho se sobrar (pasta inexistente não é falha); remover o desvio `except TypeError`; a limpeza também vale se o pedido chegar logo depois de uma falha. Manter os nomes `_PROCESS_JOBS` e `_JOBS_LOCK` usados pelos testes atuais. Regras BR2.3, BR2.4, BR3.2, BR3.3.
- [x] Step 7: Escrever e rodar `tests/test_interrupt_webapp.py` (7 testes das rotas: parada sem planilha, temporários apagados, aviso de sobra, pedido tarde demais, novo processamento depois, 409, 404).
- [x] Step 8: Na página de notas (`src/webapp.py`): botão Interromper processamento (`data-testid`), diálogo acessível pelo teclado, estados "Interrompendo" e "Interrompido" anunciados em texto, resultado anterior restaurado, aviso de "terminou antes", falha e perda de contato. Regras BR1.1 a BR1.4, BR4.1 a BR4.4, BR4.6.
- [x] Step 9: No modo demonstração (`WEBAPP_E2E_DEMO=1`), permitir que o processamento fique em andamento e seja interrompido (contrato C4), sem mudar o tempo quando ninguém interrompe.
- [x] Step 10: Escrever e rodar `tests/e2e/test_interrupt_notes_e2e.py` (3 testes com Playwright: interromper e ver "Interrompido" com o resultado anterior; desistir no diálogo; iniciar e concluir outro depois). Não grava screenshots.
- [x] Step 11: Rodar Black e Ruff nos arquivos alterados, comentar o que for necessário e gerar `code-summary.md`, `traceability.json` e `source-manifest.json`.

## Fora deste plano

- Changelog, documentação e screenshots ficam para a U5.
- Dividendos, outra aba, recarga, reinício, encerramento e `POST /api/process` ficam para a U2.
- A verificação completa roda os testes de ponta a ponta atuais, que regravam imagens em `docs/img/` e usam a porta 8010; feche a aplicação antes e as imagens alteradas serão mostradas a você, sem serem descartadas.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implementamos cada camada testável e, em seguida, escrevemos e executamos os testes dessa camada.",
  "scope": "feature",
  "test_strategy": "standard",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: test-after\n- **Methodology evidence**: A pessoa responsável escolheu, na entrevista de 26/12/2026 (Q2, opção A), escrever os testes depois de cada parte do código.\n- **Ordering**: Implementamos cada camada testável e, em seguida, escrevemos e executamos os testes dessa camada.\n- Os testes cobrem pelo menos 80% das linhas do código novo ou alterado. A cobertura total é só informada e não bloqueia a entrega.\n- Os testes devem rodar no GitHub a cada pull request, em Windows, Mac e Linux, e passar antes do merge. Em 26/12/2026, essa automação ainda precisava ser criada.\n- Usamos pytest e Playwright na versão Python, `cargo test` na versão Rust e `node --test` para a cópia da tabela na página Rust.\n- Em 26/12/2026, a versão Rust ainda não tinha ferramenta de cobertura; é preciso escolher uma para verificar os 80%.\n- Nos testes de concorrência, controlamos o processamento com barreiras, eventos e uma leitura simulada, sem PDFs reais."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "test-after",
    "runner_step": "Verify the existing test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Verify the existing test runner/configuration and record the exact unit-scoped command.",
      "Data model / database behavior - implement.",
      "Data model / database behavior - write and run its tests after implementation.",
      "Repository / data access - implement.",
      "Repository / data access - write and run its tests after implementation.",
      "Business logic - implement.",
      "Business logic - write and run its tests after implementation.",
      "API / endpoint - implement.",
      "API / endpoint - write and run its tests after implementation.",
      "Frontend behavior - implement.",
      "Frontend behavior - write and run its tests after implementation.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:680654183cdb3d18172e19d7dc0e2ddfcb24089cfb3ea19968367e03685d331c",
  "contract_sha256": "sha256:7cbb8d09c4e528812f346ba38c80b93cd07c5c9f298f7896ac019f136d69e1f5"
}
```
