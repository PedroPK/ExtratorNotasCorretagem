# Rastreabilidade entre as partes

Gerado de `aidlc engine sensor-traceability --stage build-and-test`.

**Veredito: com ressalvas.** Os itens sem cobertura por história estão explicados abaixo.

| Item | Situação |
|---|---|
| FR8.1 | construído; aparece descoberto porque agrupa AC5.2.3 (tag), que fica para depois do merge |
| FR8.2 | construído; mesma razão |
| FR8.3 | changelog feito; tag depois do merge |
| NFR2 | verificado na matriz do resumo (91% e 88,4%) |
| NFR3 | etapa de automação (ci-pipeline) |
| NFR4 | etapa de automação (ci-pipeline) |
| NFR5 | verificado na matriz do resumo |
| AC5.2.3 | adiado: tag v1.9.0 depois do merge |

## Cobertura por item

| Item | Coberto | Onde |
|---|---|---|
| FR1.1 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| FR1.2 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| FR1.3 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7; AC1.2.1; AC1.2.2 |
| FR1.4 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| FR2.1 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| FR2.2 | sim | AC1.2.1; AC1.2.2 |
| FR2.3 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| FR2.4 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| FR2.5 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7; AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7; AC2.2.1; AC2.2.2; AC2.2.3; AC2.2.4 |
| FR3.1 | sim | AC1.3.1; AC1.3.2; AC1.3.3; AC1.3.4 |
| FR3.2 | sim | AC1.3.1; AC1.3.2; AC1.3.3; AC1.3.4 |
| FR3.3 | sim | AC1.3.1; AC1.3.2; AC1.3.3; AC1.3.4 |
| FR4.1 | sim | AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7; AC2.2.1; AC2.2.2; AC2.2.3; AC2.2.4 |
| FR4.2 | sim | AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7; AC2.2.1; AC2.2.2; AC2.2.3; AC2.2.4 |
| FR4.3 | sim | AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7 |
| FR4.4 | sim | AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7 |
| FR4.5 | sim | AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7 |
| FR5.1 | sim | AC3.1.1 |
| FR5.2 | sim | AC3.2.1; AC3.2.2 |
| FR6.1 | sim | AC4.1.1; AC4.1.2 |
| FR6.2 | sim | AC4.1.1; AC4.1.2 |
| FR7.1 | sim | AC5.1.1; AC5.1.2 |
| FR7.2 | sim | AC5.1.1; AC5.1.2 |
| FR8.1 | não | AC5.2.1; AC5.2.2; AC5.2.3 |
| FR8.2 | não | AC5.2.1; AC5.2.2; AC5.2.3 |
| FR8.3 | não | AC5.2.1; AC5.2.2; AC5.2.3 |
| NFR1 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7; AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7; AC2.2.1; AC2.2.2; AC2.2.3; AC2.2.4 |
| NFR2 | não | - |
| NFR3 | não | - |
| NFR4 | não | - |
| NFR5 | não | - |
| NFR6 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7 |
| NFR7 | sim | AC1.1.1; AC1.1.2; AC1.1.3; AC1.1.4; AC1.1.5; AC1.1.6; AC1.1.7; AC2.1.1; AC2.1.2; AC2.1.3; AC2.1.4; AC2.1.5; AC2.1.6; AC2.1.7; AC2.2.1; AC2.2.2; AC2.2.3; AC2.2.4 |
| AC1.1.1 | sim | u1-interromper-notas-python: src/webapp.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC1.1.2 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC1.1.3 | sim | u1-interromper-notas-python: tests/test_interrupt_extraction.py; u3-rust-interromper-reiniciar: rust/tests/interrupt_extraction.rs |
| AC1.1.4 | sim | u1-interromper-notas-python: tests/test_interrupt_webapp.py; u3-rust-interromper-reiniciar: rust/tests/interrupt_web.rs |
| AC1.1.5 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC1.1.6 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC1.1.7 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC1.2.1 | sim | u2-python-restante: tests/e2e/test_interrupt_dividends_e2e.py; u3-rust-interromper-reiniciar: rust/tests/interrupt_web.rs |
| AC1.2.2 | sim | u2-python-restante: tests/test_image_jobs.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC1.3.1 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC1.3.2 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC1.3.3 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC1.3.4 | sim | u1-interromper-notas-python: tests/e2e/test_interrupt_notes_e2e.py; u3-rust-interromper-reiniciar: rust/tests/interrupt_web.rs |
| AC2.1.1 | sim | u2-python-restante: src/webapp.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC2.1.2 | sim | u2-python-restante: tests/test_system_routes.py; u3-rust-interromper-reiniciar: rust/tests/system_routes.rs |
| AC2.1.3 | sim | u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC2.1.4 | sim | u2-python-restante: tests/test_system_routes.py |
| AC2.1.5 | sim | u2-python-restante: tests/test_system_routes.py; u3-rust-interromper-reiniciar: rust/tests/system_routes.rs |
| AC2.1.6 | sim | u2-python-restante: tests/test_system_routes.py; u3-rust-interromper-reiniciar: rust/tests/system_routes.rs |
| AC2.1.7 | sim | u2-python-restante: tests/e2e/test_interrupt_dividends_e2e.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC2.2.1 | sim | u2-python-restante: tests/e2e/test_interrupt_dividends_e2e.py; u3-rust-interromper-reiniciar: rust/assets/notes.html |
| AC2.2.2 | sim | u2-python-restante: tests/test_system_routes.py; u3-rust-interromper-reiniciar: rust/src/web.rs |
| AC2.2.3 | sim | u2-python-restante: tests/test_system_routes.py; u3-rust-interromper-reiniciar: rust/tests/system_routes.rs |
| AC2.2.4 | sim | u2-python-restante: tests/test_system_routes.py; u3-rust-interromper-reiniciar: rust/tests/system_routes.rs |
| AC3.1.1 | sim | u2-python-restante: tests/e2e/test_interrupt_dividends_e2e.py; u3-rust-interromper-reiniciar: rust/tests/interrupt_web.rs |
| AC3.2.1 | sim | u2-python-restante: tests/e2e/test_interrupt_dividends_e2e.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC3.2.2 | sim | u2-python-restante: src/webapp.py; u3-rust-interromper-reiniciar: tests/e2e/test_interrupt_rust_e2e.py |
| AC4.1.1 | sim | u4-rust-ocr-mac-linux: rust/tests/ocr_images.rs |
| AC4.1.2 | sim | u4-rust-ocr-mac-linux: rust/tests/ocr_web.rs |
| AC5.1.1 | sim | u5-documentacao-entrega: tests/test_senha_fora_do_codigo.py |
| AC5.1.2 | sim | u5-documentacao-entrega: tests/test_senha_fora_do_codigo.py |
| AC5.2.1 | sim | u5-documentacao-entrega: README.md |
| AC5.2.2 | sim | u5-documentacao-entrega: tests/e2e/test_webapp_e2e.py |
| AC5.2.3 | não | - |
