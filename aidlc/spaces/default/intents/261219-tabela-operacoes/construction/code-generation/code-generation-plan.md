# Plano de implementação

## Summary

- Builds: tabela de operações com filtros, paginação e duas ações de cópia.
- Touches: `src/webapp.py`, testes web existentes e testes de interação da tabela.
- Tests: testes orientados aos oito requisitos, incluindo casos de interface e limites.

## Contexto e impacto

O resultado de notas usa `preview_rows` limitado a 400 registros e `sheets_text` integral. O plano mantém os contratos existentes e acrescenta os dados necessários à navegação e filtragem completa. O fluxo de dividendos e as exportações devem permanecer inalterados. A configuração existente de pytest e Playwright será reutilizada sem enfraquecer seus critérios.

## Etapas

- [x] Step 1 — Verificar o runner e estabelecer o resultado inicial dos testes existentes antes de alterar o código; registrar falhas preexistentes.
- [x] Step 2 — Adaptar o resultado de notas em `src/webapp.py` para disponibilizar as operações completas à tabela, preservando preview, cópia integral e download existentes. Implementa FR1, FR3, FR4, FR5 e NFR1.
- [x] Step 3 — Adicionar e executar testes de API em `tests/test_webapp.py` para dados completos, inclusive mais de 400 operações, ordem, valores e compatibilidade dos campos existentes. Implementa FR3, FR5 e NFR1.
- [x] Step 4 — Implementar a apresentação da tabela, filtros combinados em cada cabeçalho, paginação navegável e quantidade de linhas configurável; tratar resultados vazios e entradas inválidas. Implementa FR1, FR2 e FR3.
- [x] Step 5 — Implementar botões distintos para copiar o resultado filtrado completo ou todas as operações, preservando cabeçalhos, ordem e valores, com mensagens de sucesso e erro. Implementa FR4, FR5, FR6, NFR1 e NFR2.
- [x] Step 6 — Adicionar e executar testes de interação orientados aos requisitos, com dados sintéticos, múltiplas páginas, filtros combinados, resultado vazio, tamanho inválido e falha da área de transferência. Implementa FR1–FR6 e NFR1–NFR2.
- [x] Step 7 — Registrar execução, limitações e rastreabilidade nos artefatos desta etapa; documentar o comportamento ao usuário onde necessário.

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "org",
  "ordering": "implement each applicable testable layer, then write and run that layer's tests.",
  "scope": "express",
  "test_strategy": "minimal",
  "project_type": "brownfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    }
  ],
  "obligations": {
    "strategy": "minimal",
    "strategy_volume": [
      "One verifiable test per requirement at the narrowest effective level.",
      "At least one happy-path unit test per component.",
      "Unit tests are the default; a bugfix/security scope floor may require an integration or E2E regression when that is the narrowest level that reproduces the defect."
    ],
    "scope_floor": [
      "Keep the existing test suite green.",
      "This scope adds no extra new-test floor beyond the selected test strategy."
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
  "input_sha256": "sha256:cff7d75ead70300a3346098ff62caa3129571437ff17d6c28091c2ae9e854e86",
  "contract_sha256": "sha256:8dc162b647d4a0393008077356256bc796702bc876b60dcef87cbd9e02362c9f"
}
```
