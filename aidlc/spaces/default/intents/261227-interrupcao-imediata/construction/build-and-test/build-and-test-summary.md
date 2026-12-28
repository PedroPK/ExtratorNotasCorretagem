# Resumo de build e testes

## Situação

Build e testes passaram neste Mac Intel. O resultado da etapa **não** é de sucesso pleno: o NFR2 não é atendido na primeira imagem lida depois de uma interrupção, e o NFR4 ainda não foi verificado.

- Testes gerados: unidade, integração e navegador (Chromium, pelo Playwright), em Python; unidade e integração em Rust; um teste em Node.
- Estratégia mínima: não há instruções separadas de integração, desempenho ou segurança.
- Cobertura esperada: ao menos 80% das linhas novas ou alteradas, em Python e em Rust. A entrega não tem unidades separadas.

## Target Verification Matrix

| Target ID | Source | Expected | Actual | Evidence | Owning Stage | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| NFR1 | requirements.md | "Interrompido" em até 3 s | 0,02 a 0,16 s; testes com limite de 3 s passaram | code-summary.md; test-results.md | build-and-test | Met |
| NFR2 | requirements.md | no máximo 2 s a mais | uso seguido dentro do limite, salvo um valor isolado; primeira imagem após interromper: 2 a 6 s a mais | code-summary.md, "Medições" (não repetidas nesta etapa) | build-and-test | Not Met |
| NFR3 | requirements.md | testes com leitura presa, em Python e Rust | presentes e passando | tests/test_reading_process.py, rust/tests/readers.rs | build-and-test | Met |
| NFR4 | requirements.md | testado em Windows, Mac e Linux pelo GitHub | só Mac Intel local | nenhuma execução no GitHub com estas mudanças | build-and-test | Unverified |
| NFR5-cobertura | requirements.md; team.md | ao menos 80% das linhas novas ou alteradas | Python 93%, Rust 93% | test-results.md | build-and-test | Met |
| NFR5-qualidade | requirements.md | Black, Ruff, fmt e clippy sem problemas no código alterado | nenhum problema | check_quality.py | build-and-test | Met |
| SUITE | Testing Contract | testes existentes continuam passando | todos passaram | test-results.md | build-and-test | Met |
| CI | Testing Contract; team.md | rodar os testes no CI antes do merge | não se aplica aqui | o plano não tem a etapa CI Pipeline | nenhuma | N/A |

## Prontidão

- Build: pronto.
- Testes: passam localmente.
- Entrega: depende do pull request, onde os testes rodam em Windows, Linux e nos dois Macs.

## Limitações e pendências

- Nenhum teste com nota ou extrato real, nem com PDF protegido por senha.
- O código de OCR exclusivo do Windows em Rust não foi compilado aqui.
- A leitura que não se consegue encerrar (FR1.4) só tem teste em Python.
- A demora do NFR2 foi aceita pela pessoa responsável na aprovação do código.
- O aviso de compilação em `rust/src/dashboard.rs:46` está em arquivo que esta entrega não alterou.
