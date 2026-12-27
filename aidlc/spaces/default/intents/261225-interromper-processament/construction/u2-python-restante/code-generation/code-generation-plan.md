# Plano de código: restante do Python (U2)

## Summary

- Builds: interromper a leitura de dividendos, um processamento por vez, retomar o controle ao recarregar, e Reiniciar e Encerrar que interrompem antes de agir
- Touches: src/processing_jobs.py, src/webapp.py, tests/
- Tests: cerca de 30 testes: gerenciador, rotas de imagem e antigas, rotas de sistema e 5 de ponta a ponta na página

Histórias: US1.2, US2.1, US2.2, US3.1 e US3.2, em Python. Regras: `functional-design/rules.md` da U2. Contratos: C1, C2 e C4.

Ordem (test-after): cada camada é implementada e em seguida testada. Não há camada de banco de dados.

## Passos

- [x] Step 1: Rodar os testes atuais sem os de ponta a ponta, antes de mudar o código, e anotar o resultado. O ambiente já está preparado desde a U1. (todas)
- [x] Step 2: Em `src/processing_jobs.py`: acrescentar processamento atual, bloquear e liberar inícios (`app_action`, `app_action_error`), esperar ficar livre e falhar a parada; o início recusa também quando há ação pendente. Registrar uma ação limpa o erro anterior. Regras BR2.1, BR3.2, BR3.5, BR3.6. (US2.1, US2.2, US3.1)
- [x] Step 3: Escrever e rodar `tests/test_system_actions.py` (7 testes: bloqueio de início, segunda ação igual e diferente, espera, falhar a parada só a partir de cancelling, erro limpo). (US2.1, US3.1)
- [x] Step 4: Em `src/webapp.py`, leitura de imagem como processamento: `POST /api/process-image/start`; `/api/process-image` e `/api/process` passam pelo gerenciador, com sinal de parada, ponto sem volta, limpeza de parciais e encerramento do job em todos os caminhos; um erro inesperado na limpeza da parada chama falhar a parada, na thread do job e também nas rotas antigas. No modo demo, `e2e_interrupt` mantém a imagem em andamento. Regras BR1.1, BR1.2, BR2.2, BR3.5, BR5.1. (US1.2, US3.1)
- [x] Step 5: Escrever e rodar `tests/test_image_jobs.py` (8 testes: descarte do resultado, imagem inválida, falha de leitura, zero lançamentos, rotas antigas interrompidas e sempre encerradas, 409). (US1.2, US3.1)
- [x] Step 6: Em `src/webapp.py`, sistema: `GET /api/process/current`; `reboot` e `shutdown` respondem na hora com `interrupting_job` (o job ativo, mesmo que já esteja gravando) e agem depois; 409 para a outra ação; se o job terminar `failed` (também na gravação) ou o processo auxiliar não puder ser criado, não agir e preencher `app_action_error`; porta 8010 num só lugar. Atualizar em `tests/test_webapp.py` o que esperava o comportamento antigo. Regras BR3.2 a BR3.6, BR3.8. (US2.1, US2.2)
- [x] Step 7: Escrever e rodar `tests/test_system_routes.py` (8 testes, sem reiniciar nem encerrar de verdade: ordem parar e depois agir, gravação em curso, sobra de arquivo, falha, segunda ação, porta). (US2.1, US2.2)
- [x] Step 8: Na página (`src/webapp.py`): interromper dividendos com diálogo e estados; as abas Notas e Dividendos refletem o mesmo processamento; consultar o atual ao abrir e antes de Processar, Reiniciar e Encerrar; confirmação de Reiniciar e Encerrar; espera sem prazo até a parada, com o boot_id lido de `/api/system/health` quando a página foi recarregada; anunciar o encerramento só quando o servidor parar de responder. Novos elementos com `data-testid`, teclado e anúncio em texto. Regras BR1.3, BR1.4, BR2.3, BR2.4, BR3.1, BR3.7, BR3.9, BR4.1, BR4.2. (US1.2, US2.1, US2.2, US3.1, US3.2)
- [x] Step 9: Escrever e rodar `tests/e2e/test_interrupt_dividends_e2e.py` (5 testes com Playwright: interromper dividendos, aviso na outra aba, recarregar durante o processamento, confirmar e desistir de Encerrar com as rotas de sistema simuladas, Reiniciar com falha). Não grava screenshots. (US1.2, US2.2, US3.1, US3.2)
- [x] Step 10: Gerar `code-summary.md`, `traceability.json` e `source-manifest.json`, com comentários no código onde for preciso. (todas)

## Fora deste plano

- Versão Rust (U3 e U4). Changelog, documentação e screenshots (U5).
- O reinício e o encerramento reais, com o processo saindo e voltando, não são exercitados pelos testes automáticos.
- Black e Ruff continuam pendentes, como na U1: `src/webapp.py` inteiro está fora do formato do Black, e o Ruff instalado rejeita a configuração. Precisa ser resolvido antes da entrega.
- A verificação completa regrava as imagens em `docs/img/` e usa a porta 8010.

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
