# Plano de geração de código: versão Rust

## Summary

- Builds: versão Rust da aplicação atual em `rust/`, com o Python preservado e métricas identificadas por linguagem
- Touches: `rust/` (novo), `src/extratorNotasCorretagem.py` e `src/execution_stats.py` (campo aditivo de origem), testes em `rust/` e um teste Python do campo novo
- Tests: cerca de 15 testes de requisito/componente na versão Rust, mais a suíte Python existente

O contrato de testes vigente é test-after: cada camada é implementada e, em seguida, recebe e executa seus testes. O pedido original privilegiava TDD; a postura ainda não afirmada do time permanece test-after.

## Implementation steps

- [x] Step 1. Criar o esqueleto `rust/` com `Cargo.toml`, binários da CLI, da web de notas e do dashboard, e leitura de `resouces/application.properties`. FR2, FR2.1, FR2.2
- [x] Step 2. Verificar o runner: `cargo test --manifest-path rust/Cargo.toml` e registrar o comando em `unit-test-instructions.md`. FR11
- [x] Step 3. Implementar o modelo de operação (`Data`, `Ticker`, `Operação`, `Quantidade`, `Preço`) e o JSON de execução com `implementation` (`python` ou `rust`). FR3, FR10, FR10.1, FR10.2
- [x] Step 4. Escrever e executar os testes do modelo e do JSON de execução. FR10, NFR2
- [x] Step 5. Implementar leitura de configuração, mapeamentos e listagem de PDF/ZIP. FR2.2, FR3, FR3.1
- [x] Step 6. Escrever e executar os testes de configuração e listagem. FR3.1
- [x] Step 7. Implementar extração de PDF, números brasileiros, mapeamento de ticker, deduplicação, filtros e exportação CSV/XLSX/JSON. FR3, FR3.2, FR3.3, FR3.4, FR4, FR4.1, FR4.2
- [x] Step 8. Escrever e executar os testes de extração, mapeamento, deduplicação e exportação, inclusive paridade com fixture de referência Python. FR4, FR11.1, FR11.2, NFR1
- [x] Step 9. Implementar o laço sequencial e o paralelo local com a mesma precedência de flag. FR5, FR5.1
- [x] Step 10. Escrever e executar os testes de sequencial/paralelo e da flag. FR5
- [x] Step 11. Implementar a API HTTP da web de notas, do OCR de dividendos e do dashboard. FR6, FR7, FR8
- [x] Step 12. Escrever e executar os testes das APIs. FR6, FR7, FR8
- [x] Step 13. Implementar as páginas da web de notas e do dashboard, com `data-testid` nos controles interativos. FR6, FR8
- [x] Step 14. Escrever e executar os testes de comportamento das páginas. FR6, FR8
- [x] Step 15. Implementar os utilitários de mapeamento em Rust. FR9
- [x] Step 16. Escrever e executar os testes dos utilitários. FR9
- [x] Step 17. Acrescentar o campo aditivo `implementation: python` na gravação Python das métricas, sem alterar a extração. FR1, FR10.2, NFR4
- [x] Step 18. Executar a suíte Python existente e o teste do campo novo. FR1.1, FR11.3, NFR4
- [x] Step 19. Configuração de build (`rust/Cargo.toml`) e instruções de execução em `code-summary.md`. FR2
- [x] Step 20. Documentação inline, `code-summary.md` e `traceability.json`. FR11

## Traceability

| Step | Requirements |
| --- | --- |
| 1-2 | FR2, FR2.1, FR2.2, FR11 |
| 3-4 | FR3, FR10, FR10.1, FR10.2, NFR2 |
| 5-6 | FR2.2, FR3, FR3.1 |
| 7-8 | FR3.2, FR3.3, FR3.4, FR4, FR4.1, FR4.2, FR11.1, FR11.2, NFR1 |
| 9-10 | FR5, FR5.1 |
| 11-14 | FR6, FR7, FR8 |
| 15-16 | FR9 |
| 17-18 | FR1, FR1.1, FR1.2, FR10.2, FR11.3, NFR3, NFR4 |
| 19-20 | FR2, FR11 |

NFR3 (testes primeiro) fica registrado como pedido do produto; a ordem efetiva segue o Testing Contract test-after até a postura do time mudar.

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
