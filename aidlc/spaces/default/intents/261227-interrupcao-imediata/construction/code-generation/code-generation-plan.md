# Plano de código: interrupção imediata

## Resumo

A leitura de PDF e de imagem passa a rodar em processos leitores, separados da aplicação, que são encerrados quando a parada é pedida. Os processos são reaproveitados entre arquivos e processamentos, para o uso normal não ficar mais de 2 s mais lento (NFR2).

## Decisões

- **Python:** `multiprocessing` com `spawn` nos três sistemas. A thread do job envia o arquivo ao leitor e espera a resposta, conferindo o pedido de parada a cada 0,1 s.
- **Rust:** o próprio executável é chamado em um modo leitor oculto, com mensagens pela entrada e saída padrão.
- **Linha de comando:** continua lendo no próprio processo.
- **Não muda:** gravação da planilha, interpretação dos PDFs e imagens, contratos HTTP.

## Passos

- [x] 1. Python: módulo `src/reading_process.py` (grupo de leitores, envio, espera, encerramento) (FR1.1, FR1.2, FR1.3, FR1.4)
- [x] 2. Python: notas sequenciais e paralelas usam o leitor quando há pedido de parada (FR1.1, FR2.1, FR2.4)
- [x] 3. Python: imagem de dividendos usa o leitor (FR1.2)
- [x] 4. Python: Reiniciar e Encerrar encerram os leitores antes de sair (FR1.5)
- [x] 5. Python: textos das telas e do servidor (FR3.1)
- [x] 6. Testes Python da parada no meio de um arquivo (NFR1, NFR3)
- [x] 7. Rust: modo leitor e grupo de processos (FR1.1 a FR1.5)
- [x] 8. Rust: notas, paralelo e imagem usam o leitor; textos (FR1, FR3.1)
- [x] 9. Testes Rust (NFR3)
- [x] 10. Medir o tempo de parada e o custo no uso normal (NFR1, NFR2)
- [x] 11. `CHANGELOG.md` 1.10.0, `README.md`, `docs/QUICKSTART.md`, `docs/ARQUITETURA_ORQUESTRACAO.md` se citar a espera, e screenshots (FR3.2)
- [x] 12. Suítes, cobertura de 80% e verificações de qualidade (NFR4, NFR5)

## Testing Contract

```json
{
  "version": 1,
  "methodology": "test-after",
  "source": "team",
  "ordering": "Implementamos cada camada testável e, em seguida, escrevemos e executamos os testes dessa camada.",
  "scope": "express",
  "test_strategy": "minimal",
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
  "input_sha256": "sha256:671d76a838f903c7ee3b02281214e41d4e79b860fe88281c9153b4caf17d03fc",
  "contract_sha256": "sha256:29ae085d5ebbe586cfd0998ef7710578b93dd09af47d24fa7522c718c237e848"
}
```
