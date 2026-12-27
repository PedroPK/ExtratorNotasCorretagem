# Reverse Engineering Timestamp

## Run Record

- Date: 2026-12-26
- Commit: af7a2234f66191e7b0d91ad8b25b1b618c576997
- Intent: 261225-interromper-processament
- Depth: Standard
- Scan: varredura focada em processamento, interrupção, reinício e encerramento, nas versões Python e Rust; o restante do texto vem da varredura de 2026-12-21

## Scope of Analysis

```yaml
scope_version: 1
kind: partial
intent: interromper-processament
fingerprint: 2f533b7fdb1c0c54843133f002d07987eb26ea1a
analyzed:
  paths:
    - src/webapp.py
    - src/orchestration.py
    - src/extratorNotasCorretagem.py
    - src/config.py
    - src/execution_stats.py
    - src/feature_flags.py
    - rust/Cargo.toml
    - rust/src/
    - rust/tests/
    - rust/assets/notes.html
    - tests/conftest.py
    - tests/test_webapp.py
    - tests/test_orchestration.py
    - tests/test_execution_stats.py
    - tests/test_implementation_field.py
    - tests/test_stats_webapp.py
    - tests/e2e/test_webapp_e2e.py
    - tests/e2e/test_notes_table.py
    - README.md
    - docs/ARQUITETURA_ORQUESTRACAO.md
  components:
    - Extrator CLI
    - Processamento de PDF
    - Mapeamento de tickers
    - Deduplicação de datas
    - Orquestração paralela
    - Exportação de dados
    - Configuração
    - Feature flags
    - Estatísticas de execução
    - Webapp de notas e dividendos
    - CLI Rust
    - Núcleo Rust de extração
    - Orquestração Rust
    - Configuração e flags Rust
    - Exportação e estatísticas Rust
    - Webapp Rust
    - OCR e dividendos Rust
    - Utilitários de mapeamento Rust
    - Suite de testes Rust
shallow:
  paths:
    - docs/img/
    - docs/AIDLC_BRANCHES.md
    - docs/ANALISE_ESTRUTURA_PDFS.md
    - docs/IMPLEMENTATION_SUMMARY.md
    - docs/QUICKSTART.md
    - docs/RELEASE_NOTES.md
    - docs/SAST_QUICK_REFERENCE.md
    - docs/SAST_RESULTS.md
    - docs/TESTING.md
    - docs/ToDos.txt
    - docs/YEAR_FILTER.md
    - src/validations/
    - src/resouces/
    - src/stats_webapp.py
    - src/gerar_ticker_mapping.py
    - src/sanitize_tickers.py
    - src/collect_asset_descriptions.py
    - src/review_unmapped_mappings.py
    - rust/assets/dashboard.html
    - rust/Cargo.lock
    - tests/README.md
    - tests/exemplo_novo_teste.py
    - tests/e2e/fixtures/
    - tests/test_collect_asset_descriptions.py
    - tests/test_data_sorting.py
    - tests/test_decimal_formatting.py
    - tests/test_export_formats.py
    - tests/test_extrator_main.py
    - tests/test_gerar_ticker_mapping.py
    - tests/test_logging_output.py
    - tests/test_regex_patterns.py
    - tests/test_review_unmapped_mappings.py
    - tests/test_sanitize_tickers.py
    - tests/test_ticket_mapping.py
    - scripts/
    - resouces/
    - CHANGELOG.md
    - pyproject.toml
    - pytest.ini
    - .bandit
```
