# Rastreabilidade final

**Veredito: reprovado em dois requisitos (NFR2 e NFR4).** Fonte: `aidlc engine sensor-traceability --stage build-and-test`. A entrega não tem unidades separadas; a etapa responsável é a geração de código.

| ID | Coberto | Arquivo |
| --- | --- | --- |
| FR1.1 | sim | src/reading_process.py |
| FR1.2 | sim | src/ocr_reading.py |
| FR1.3 | sim | rust/src/readers.rs |
| FR1.4 | sim | src/webapp.py |
| FR1.5 | sim | rust/src/web.rs |
| FR2.1 | sim | tests/test_reading_process.py |
| FR2.2 | sim | tests/test_interrupt_webapp.py |
| FR2.3 | sim | tests/e2e/test_interrupt_notes_e2e.py |
| FR2.4 | sim | rust/tests/readers.rs |
| FR3.1 | sim | rust/assets/notes.html |
| FR3.2 | sim | CHANGELOG.md |
| NFR1 | sim | tests/test_reading_process.py |
| NFR2 | não | não atendido na primeira imagem após interrupção; aceito pela pessoa responsável |
| NFR3 | sim | rust/tests/readers.rs |
| NFR4 | não | depende dos testes no GitHub, no pull request |
| NFR5 | sim | scripts/check_quality.py |
