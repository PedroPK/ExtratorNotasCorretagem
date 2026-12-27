# Plano de código: documentação e entrega (U5)

## Summary

- Builds: changelog 1.9.0, README e QUICKSTART explicando o botão Interromper, o novo Reiniciar e Encerrar e a leitura de imagens em Rust; screenshots novos com o botão; os três scripts de validação passam a usar a senha da configuração
- Touches: CHANGELOG.md, README.md, docs/QUICKSTART.md, docs/img/, src/validations/, tests/
- Tests: 5 testes novos (senha fora do código e capturas da interrupção), mais a suíte existente

Histórias: US5.1 e US5.2. Requisitos: FR7 e FR8. Contrato: C4 (modo demonstração).

Ordem (test-after): cada camada é implementada e em seguida testada. Não há camada de banco de dados nem de rotas novas.

## Passos

- [x] Step 1: Rodar a suíte Python antes de mudar o código e anotar o resultado. (US5.1, US5.2)
- [x] Step 2: Fazer `debug_simple.py`, `debug_validation.py` e `test_pdf_extract.py` usarem a senha da configuração, sem escrever a senha em lugar nenhum; `pdf.password` continua vazio. (US5.1)
- [x] Step 3: Escrever e rodar `tests/test_senha_fora_do_codigo.py` (3 testes: nenhum dos três scripts tem senha literal, eles usam a configuração, `pdf.password` está vazio). (US5.1)
- [x] Step 4: Em `tests/e2e/test_webapp_e2e.py`, gerar em modo demonstração capturas do botão durante o processamento, da confirmação e do estado interrompido (2 testes ou passos novos), e rodá-lo para atualizar `docs/img/`. Conferir cada imagem. (US5.2)
- [x] Step 5: Atualizar `README.md` e `docs/QUICKSTART.md`: o botão Interromper (o que para e o que não para), Reiniciar e Encerrar com processamento ativo, um processamento por vez, o limite de 50 MB por envio na versão Rust, o comando `preparar_ocr` no Mac e no Linux, o uso de `--release` e a senha de PDF escrita só no computador de quem usa; inserir as imagens novas. (US5.2)
- [x] Step 6: Registrar a versão 1.9.0 no `CHANGELOG.md`. (US5.2)
- [x] Step 7: Conferir que a senha não aparece em nenhum arquivo versionado alterado nem novo, sem exibi-la, e rodar a suíte Python. (US5.1)
- [x] Step 8: Gerar `code-summary.md`, `traceability.json` e `source-manifest.json`. (todas)

## Fora deste plano

- A tag `v1.9.0` é criada só depois que o pull request entrar no `main`.
- A senha continua no histórico antigo do git; reescrever o histórico exigiria push forçado, que as regras do projeto proíbem.
- Black e Ruff de `src/webapp.py`, automação no GitHub e cobertura em Rust ficam para as etapas seguintes.
- `docs/RELEASE_NOTES.md` não está nos requisitos e não muda.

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
