# Plano de código: interromper, reiniciar e encerrar em Rust (U3)

## Summary

- Builds: em Rust, o mesmo que a versão Python já faz: interromper, um processamento por vez, retomar ao recarregar, e Reiniciar e Encerrar que param antes de agir, com reinício de verdade
- Touches: rust/src/, rust/assets/notes.html, rust/tests/, tests/e2e/
- Tests: cerca de 35 testes: gerenciador, leitura, rotas, sistema, ordenação e 4 de ponta a ponta na página Rust

Histórias: US1.1 a US1.3, US2.1, US2.2, US3.1 e US3.2, em Rust. Regras: `functional-design/rules.md` da U3. Contrato: C1.

Ordem (test-after): cada camada é implementada e em seguida testada. Não há camada de banco de dados.

## Passos

- [x] Step 1: Rodar `cargo test` antes de mudar o código e anotar o resultado. A correção do `zip` 9 já está no código, sem commit. (todas)
- [x] Step 2: Criar `rust/src/jobs.rs`: gerenciador com tipos próprios (job e ação do sistema), um lock só, ponto sem volta, falhar a parada, passagem de `queued` para `failed` e referência ao último job criado. Regras BR2.3, BR3.1, BR4.1. (US1.1, US3.1)
- [x] Step 3: Escrever e rodar `rust/tests/jobs.rs` (8 testes). (US1.1, US3.1)
- [x] Step 4: Na leitura (`pipeline.rs`, `orchestration.rs`): a leitura recebe o `job_id` e a função de ponto sem volta, chamada antes de gravar estatística; parada não grava estatística nem planilha; os parciais ficam na pasta do job e são apagados; pânico de um worker vira falha do job; a leitura pode ser substituída nos testes. Linha de comando sem mudança. Regras BR2.1, BR2.2. (US1.1)
- [x] Step 5: Escrever e rodar `rust/tests/interrupt_extraction.rs` (6 testes com barreiras e leitura simulada, sequencial e paralelo). (US1.1)
- [x] Step 6: Em `web.rs`: rotas do contrato C1 para notas e imagem; o job é encerrado dentro da própria tarefa de leitura, mesmo que o navegador desconecte; a pasta temporária do envio passa a ser apagada em todos os casos (nunca a pasta de entrada); o nome do arquivo enviado é reduzido ao último componente; modo demonstração nas duas abas, com os mesmos nomes de arquivo, prazo e dados do Python (`e2e_interrupt`, 10 s, 3 registros na imagem). Regras BR1.2, BR2.4, BR3.1, BR3.2, BR5.1, BR5.3. (US1.2, US3.1)
- [x] Step 7: Escrever e rodar `rust/tests/interrupt_web.rs` (8 testes). (US1.2, US3.1)
- [x] Step 8: Reiniciar e Encerrar (`web.rs`, `bin/webapp.rs`): responder na hora e agir sem job ativo; reinício substituindo o processo no Mac e no Linux e criando um novo no Windows, com nova tentativa na porta; a ação é substituível nos testes; ordenar dividendos pela data de verdade em `dividends.rs`. Regras BR4.1 a BR4.3, BR5.2. (US2.1, US2.2)
- [x] Step 9: Escrever e rodar `rust/tests/system_routes.rs` (7 testes, incluindo a ordenação; nenhum encerra o processo de teste). (US2.1, US2.2)
- [x] Step 10: Atualizar `rust/assets/notes.html` a partir da página já renderizada do Python (para não estragar os `\t` e `\n` da cópia para planilhas), mantendo os marcadores e os `data-testid` que só o Rust tem. Rodar `rust/tests/api_pages.rs` e `rust/tests/notes_tsv.test.js` (com o Node que vem no Playwright). Regra BR1.1. (todas)
- [x] Step 11: Escrever e rodar `tests/e2e/test_interrupt_rust_e2e.py`: Playwright contra o servidor Rust em modo demonstração (4 testes: interromper notas, interromper dividendos, recarregar durante o processamento, reiniciar de verdade e ver a tela vazia). (US1.1, US1.2, US2.1, US3.2)
- [x] Step 12: Rodar `cargo fmt` e `cargo clippy` nos arquivos alterados e gerar `code-summary.md`, `traceability.json` e `source-manifest.json`. (todas)

## Fora deste plano

- Leitura de imagem no Mac e no Linux (U4). Changelog, documentação e screenshots (U5).
- O reinício no Windows não pode ser testado neste Mac; fica para o GitHub e o seu teste manual.
- A cobertura em Rust ainda não tem ferramenta; fica para a etapa de CI.
- A página copiada leva os dois achados menores abertos da U2 (espera sem fim num caso raro; uma consulta com falha é tratada como servidor parado).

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
