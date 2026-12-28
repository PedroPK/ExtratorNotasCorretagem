# Resumo do código: interrupção imediata

## Situação

Os 12 passos do plano foram executados. Um requisito não é atendido por inteiro: o **NFR2** na primeira imagem lida logo depois de uma interrupção (ver "Medições").

## Arquivos

### Novos

| Arquivo | Conteúdo |
| --- | --- |
| `src/reading_process.py` | Processos leitores em Python: criação, reaproveitamento, encerramento e repasse do log |
| `src/ocr_reading.py` | OCR da imagem, retirado de `src/webapp.py` para o leitor não importar a aplicação web |
| `rust/src/readers.rs` | Processos leitores em Rust (o mesmo executável, no modo oculto `--leitor`) |
| `tests/test_reading_process.py`, `tests/hung_readers.py` | Testes Python, com leitura presa de propósito |
| `rust/tests/readers.rs` | Testes Rust, com leitura presa de propósito |

### Alterados

- Python: `src/extratorNotasCorretagem.py`, `src/orchestration.py`, `src/webapp.py`, `src/processing_jobs.py`
- Rust: `rust/src/web.rs`, `rust/src/pipeline.rs`, `rust/src/orchestration.rs`, `rust/src/jobs.rs`, `rust/src/lib.rs`, `rust/src/bin/webapp.rs`, `rust/assets/notes.html`
- Testes: `tests/conftest.py`, `tests/e2e/test_interrupt_dividends_e2e.py`
- Documentação: `CHANGELOG.md` (1.10.0), `README.md`, `docs/QUICKSTART.md`, `docs/img/webapp_notes_interrupt_confirm.png`

## Decisões principais

- **Python:** `multiprocessing` com `spawn`; a parada é consultada a cada 0,1 s e o leitor é morto. O leitor ignora o Ctrl+C e se encerra se a aplicação morrer.
- **Rust:** o próprio executável em modo leitor, com mensagens em linhas JSON pela entrada e saída padrão.
- **Reaproveitamento:** os leitores ficam ociosos na memória entre processamentos. No teste com o servidor Python havia 6 processos filhos vivos depois dos processamentos; no Rust, 5 leitores. Todos saem junto com a aplicação.
- **Linha de comando:** continua lendo no próprio processo, como antes.
- **Senha de PDF:** não vai para a linha de comando do leitor nem para mensagens novas de log.

## Testes e cobertura

| Verificação | Resultado |
| --- | --- |
| `pytest tests` (inclui navegador, Python e Rust) | 512 passaram |
| `cargo llvm-cov` (roda os testes Rust) | todos passaram; 1 ignorado de propósito (é o leitor preso, usado por outros testes) |
| `node --test rust/tests/notes_tsv.test.js` | 1 passou (Node que vem com o Playwright; `node` não está no PATH) |
| Cobertura das linhas novas ou alteradas, Python | 93% (262 linhas, 16 sem cobertura) |
| Cobertura das linhas novas ou alteradas, Rust | 93% (316 linhas, 21 sem cobertura) |
| `python scripts/check_quality.py origin/main` | nenhum problema no código alterado |

A cobertura foi medida com `--include-untracked`, para contar os arquivos novos.

## Medições

Arquivos sintéticos em pasta temporária, neste Mac Intel. "Antes" é o `HEAD`. A máquina estava carregada durante parte da medição Rust (carga média entre 15 e 30), e há valores isolados fora do padrão.

| Medida (segundos) | Python antes | Python depois | Rust antes | Rust depois |
| --- | --- | --- | --- | --- |
| Tempo até "Interrompido" | sem comparação | 0,06 a 0,16 | sem comparação | 0,02 a 0,12 |
| Imagem, primeira da sessão | 6,0 a 7,8 | 5,5 a 6,2 (7,1 na primeira rodada) | 7,9 a 8,2 | 7,7 a 11,2 |
| Imagem, seguintes | 3,7 a 4,8 | 3,7 a 4,3 (5,7 na primeira rodada) | 6,8 a 7,8 | 6,8 a 8,1 |
| 8 PDFs, sequencial | 1,9 a 3,3 | 1,8 a 2,9 | 0,17 a 0,26 | 0,17 a 0,21 |
| 8 PDFs, paralelo | 1,9 a 2,3 | 1,0 a 2,5 | 0,10 a 0,12 | 0,10 a 0,28 |
| Imagem logo depois de interromper | não medido | 6,6 a 9,7 | não medido | 9,4 a 15,4 |

A primeira rodada Python foi feita antes de o OCR ir para `src/ocr_reading.py`.

- **NFR1:** atendido (menos de 0,2 s nas medições).
- **NFR2, sem interrupção antes:** atendido nas rodadas finais, exceto um valor isolado de 11,2 s na primeira imagem Rust de uma sessão (antes: 7,9 s na sessão correspondente), com a máquina carregada; nas outras duas sessões ela ficou abaixo do "antes".
- **NFR2, imagem logo depois de interromper:** **não atendido**. O leitor morto leva junto o motor de OCR, e a imagem seguinte o carrega de novo: em geral de 2 a 6 s a mais em Python e de 2 a 3 s em Rust, com um caso de 15,4 s sob carga alta. Os PDFs não têm esse efeito.
- Uma saída possível é manter um segundo leitor de imagem já carregado. Ela custa memória e, para repor o reserva, carrega um processo depois de "Interrompido", o que encosta no FR1.3. A decisão é de quem pede.

## Não verificado aqui

- Windows, Linux e Mac ARM: ficam para os testes do GitHub. O código de OCR exclusivo do Windows em Rust não foi compilado aqui.
- FR1.4 (leitura que não se consegue encerrar) tem teste em Python, mas não em Rust.
- Nenhum teste com nota ou extrato real, nem com PDF protegido por senha.

## Desvios do plano e observações

- O OCR foi para um módulo novo, `src/ocr_reading.py`, que o plano não previa. Sem isso, o primeiro uso depois de uma parada ficava mais lento.
- `tests/conftest.py` desliga o processo leitor nos testes anteriores, que simulam a leitura dentro do processo; `tests/test_reading_process.py` o religa.
- O Black reformatou por inteiro os arquivos alterados que ainda não passavam nele, então o diff de `tests/conftest.py` é maior que a mudança.
- A caixa do passo 1 do plano foi marcada com `sed`, e não com a ferramenta de edição; o resultado é o mesmo.
- Os testes de navegador regravam os screenshots de `docs/img/`; ficou só o da confirmação, a única tela que mudou.
