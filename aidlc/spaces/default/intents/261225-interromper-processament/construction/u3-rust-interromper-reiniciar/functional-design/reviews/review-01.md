## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T03:11:30Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261225-interromper-processament/construction/u3-rust-interromper-reiniciar/functional-design/rules.md > BR1.1 | Copiar "o HTML, o CSS e o JavaScript atuais da página de src/webapp.py" mantendo só os dois marcadores quebra a página Rust de duas formas. (1) `HTML_PAGE` não é uma string crua: o fonte tem `'\t'`, `'\n'` e `/[\t\r\n"]/`, e o arquivo Rust é servido sem tratar escapes, com `'t'`. Uma cópia do fonte estraga a tabulação copiada para o Google Sheets. (2) `rust/assets/notes.html` tem `data-testid` que a página Python não tem (`notes-process-button`, `dividend-process-button`, `notes-files`, `tab-notas`, `reboot-button`, `shutdown-button` e outros). `rust/tests/api_pages.rs` exige os dois primeiros, e a cópia os apagaria. | Dizer que se copia a página já renderizada (escapes do Python resolvidos), não o texto do fonte. Exigir que os `data-testid` existentes na página Rust sejam mantidos, junto com os novos da página Python. Indicar que `rust/tests/notes_tsv.test.js` e `api_pages.rs` continuam passando. | New |
| R-02 | Major | aidlc/spaces/default/intents/261225-interromper-processament/construction/u3-rust-interromper-reiniciar/functional-design/rules.md > BR5.3 | O Rust não tem modo demonstração para notas: `run_processing` faz a leitura real mesmo com `WEBAPP_E2E_DEMO=1`, e só `/api/process-image` devolve um dado fixo (1 registro, contra 3 no Python). BR5.3 cita apenas o nome `e2e_interrupt`. Não diz o que acontece com `e2e_sample.pdf` e com as imagens de demonstração, quais dados saem, se há planilha para baixar, qual é o prazo, nem se vale a rota de imagem com job. Sem isso, o contrato C4 (processamento demo sem PDFs reais, interrompível e fotografável) e o trabalho da U5 ficam por adivinhar. | Especificar o modo demonstração do Rust para as duas abas: nomes de arquivo reconhecidos (`e2e_sample.pdf`, `e2e_interrupt.pdf`, imagem `e2e_interrupt`), prazo de espera, dados e planilha do resultado, e passagem pelo ponto sem volta. Se a regra for "igual ao Python", escrever isso e listar os valores. | New |
| R-03 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/construction/u3-rust-interromper-reiniciar/functional-design/rules.md > BR2.2 | A leitura em Rust grava a estatística dentro de `process_path` (`pipeline.rs` e `orchestration.rs`, inclusive nos retornos antecipados de erro). O modo paralelo cria um identificador próprio para a pasta de parciais, e `persist_uploads` nunca apaga a pasta temporária de envio (na rota da pasta de entrada, ela é criada e abandonada). BR2.2 não diz que a leitura precisa receber o identificador do job e a chamada do ponto sem volta. Isso só se deduz das regras da U1 (BR2.3 e BR3.1). | Registrar que a leitura recebe o `job_id` do gerenciador (pasta de parciais) e o ponto sem volta antes de gravar a estatística, nos caminhos normal e de erro. Registrar que a pasta temporária de envio é apagada na parada e que `extrator` (linha de comando) e os testes que chamam `process_path` mantêm o comportamento. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/construction/u3-rust-interromper-reiniciar/functional-design/rules.md > BR3.1 e BR3.2 | Nas rotas que respondem no fim, o axum descarta o tratamento do pedido se o cliente desconectar. Se o encerramento do job vier depois da espera pela leitura, o job fica ativo para sempre, e todo novo início recebe 409. No paralelo, `let _ = handle.join()` engole o pânico de um worker, e o job conclui com arquivos faltando. | Exigir que o encerramento do job aconteça dentro da própria tarefa de leitura, independente da conexão. Dizer como um pânico de worker vira `failed` (ou a falha da parada, se o job estiver em `cancelling`). | New |
| R-05 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/construction/u3-rust-interromper-reiniciar/functional-design/functional-spec.md > Estados do job | O diagrama não tem a passagem de `queued` para `failed`, que BR3.1 implica (thread que não inicia, erro ao receber os arquivos). `/api/process/current` precisa do job "mais recente", mas os jobs em Rust ficam num `HashMap` sem ordem, e `entities.md` não diz como escolhê-lo. | Acrescentar `queued --> failed` ao diagrama e dizer que o gerenciador guarda qual foi o último job criado. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| Conferência manual de rastreabilidade | 29 critérios de `traceability.json` apontam para regras existentes ou têm `N/A` justificado | Sem referência quebrada |
| Conferência contra o código (`rust/src`, `rust/assets`, `rust/tests`, `src/webapp.py`) | Divergências confirmadas por leitura; nenhum teste foi executado | Base dos apontamentos acima |

### Summary

O desenho pode ser implementado: remete às regras da U1 e da U2 e ao contrato C1, e não encontrei ciclo nem referência quebrada. Antes de codificar, convém corrigir dois pontos: a instrução de copiar a página, que seguida ao pé da letra quebra a página e os testes em Rust, e o modo demonstração, que está subespecificado.
