# Reverse Engineering Timestamp

## Run Record

- Date: 2026-12-27
- Commit: 86589db137dff0358ba8a18746e1c1a04ddc32f8
- Intent: 261227-interrupcao-imediata
- Depth: Minimal
- Scan: varredura focada em como os jobs rodam e são interrompidos, nas versões Python e Rust; o restante do texto vem das varreduras anteriores

## Scope of Analysis

```yaml
scope_version: 1
kind: partial
intent: interrupcao-imediata
fingerprint: 67f709d91d9d6796d9e9608e47298dd897596072
analyzed:
  paths:
    - src/webapp.py
    - src/orchestration.py
    - src/extratorNotasCorretagem.py
    - rust/src/jobs.rs
    - rust/src/pipeline.rs
    - rust/src/orchestration.rs
    - rust/src/web.rs
    - rust/src/ocr.rs
    - rust/src/pdf.rs
    - rust/src/extract.rs
    - rust/src/export.rs
    - rust/src/pages.rs
    - rust/src/bin/webapp.rs
    - rust/assets/notes.html
  components:
    - Extrator CLI
    - Processamento de PDF
    - Orquestração paralela
    - Exportação de dados
    - Webapp de notas e dividendos
    - Núcleo Rust de extração
    - Orquestração Rust
    - Exportação e estatísticas Rust
    - Webapp Rust
    - OCR e dividendos Rust
shallow:
  paths:
    - src/config.py
    - src/execution_stats.py
    - src/feature_flags.py
    - rust/Cargo.toml
    - rust/src/
    - rust/tests/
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
    - src/processing_jobs.py
    - tests/e2e/
    - rust/src/listing.rs
    - rust/src/stats.rs
    - rust/src/ocr_assets.rs
    - .github/workflows/testes.yml
    - tests/test_processing_jobs.py
    - tests/test_interrupt_extraction.py
    - tests/test_interrupt_webapp.py
    - tests/test_image_jobs.py
    - tests/test_system_actions.py
    - tests/test_system_routes.py
```
