# Plano de código: leitura de imagens em Rust no Mac e no Linux (U4)

## Summary

- Builds: a versão Rust passa a ler imagens de dividendos no Mac e no Linux com os mesmos modelos do Python, com um comando que baixa e confere os arquivos; quando não dá para ler, a tela diz o motivo
- Touches: rust/src/, rust/vendor/rapidocr-core/ (cópia ajustada da biblioteca), rust/Cargo.toml, rust/tests/, .gitignore; baixa cerca de 31 MB de modelos e o ONNX Runtime para rust/ocr-assets/ (fora do git)
- Tests: cerca de 14 testes: as duas imagens de exemplo iguais ao Python, falhas de leitura e a preparação sem rede

História: US4.1. Regras: `functional-design/rules.md` da U4. Contrato: C3 (assinatura inalterada).

Ordem (test-after): cada camada é implementada e em seguida testada. Não há camada de banco de dados nem de tela nova.

## Passos

- [x] Step 1: Rodar `cargo test` antes de mudar o código e anotar o resultado. (US4.1)
- [x] Step 2: Copiar `rapidocr-core` 0.3.1 para `rust/vendor/rapidocr-core/`, retirar só a exigência `api-24`, incluir a licença e uma nota da origem; ligar por `path` apenas fora do Windows, com `load-dynamic` e sem download próprio; conferir que o git não ignora nenhum arquivo necessário. Regra BR3.3. (US4.1)
- [x] Step 3: Criar o módulo dos arquivos de leitura (lista por sistema, endereços oficiais, SHA-256, pasta, download por temporário, extração e geração do dicionário) e o comando `preparar_ocr`; pôr `rust/ocr-assets/` no `.gitignore`. Regras BR3.1, BR3.2. (US4.1)
- [x] Step 4: Escrever e rodar `rust/tests/ocr_assets.rs` (6 testes com arquivos locais, sem rede: hash certo, hash errado, temporário apagado, repetição, dicionário, sistema sem suporte). (US4.1)
- [x] Step 5: Em `ocr.rs`: carregar o motor pela biblioteca preparada, reaproveitar, recarregar após falha ou pânico, montar o texto na ordem do Python e devolver o motivo de cada falha, também no Windows. Regras BR1.1, BR1.2, BR2.1 a BR2.3. (US4.1)
- [x] Step 6: Rodar `preparar_ocr` neste Mac (usa a internet).
- [x] Step 7: Escrever e rodar `rust/tests/ocr_images.rs` (6 testes: `image 01` e `image 02` com o resultado do Python escrito no teste e "Hoje" trocado pela data atual; arquivos ausentes; arquivo adulterado; imagem inválida; imagem sem lançamentos). Se a interpretação em `dividends.rs` diferir do Python, corrigi-la. Regras BR1.3, BR2.1, BR2.2. (US4.1)
- [x] Step 8: Conferir a rota web de imagem: a falha chega à tela com o motivo (400 para imagem inválida, 500 ou job com falha para as demais); acrescentar 2 testes de rota. (US4.1)
- [x] Step 9: Rodar `cargo fmt` e `cargo clippy` nos arquivos alterados (não na cópia da biblioteca) e gerar `code-summary.md`, `traceability.json` e `source-manifest.json`. (US4.1)

## Fora deste plano

- Changelog, documentação da preparação e screenshots (U5).
- Automação no GitHub, que precisa rodar `preparar_ocr` antes dos testes, e a cobertura em Rust (etapa de CI).
- Linux, Mac Apple Silicon e Windows não podem ser testados neste Mac.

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
