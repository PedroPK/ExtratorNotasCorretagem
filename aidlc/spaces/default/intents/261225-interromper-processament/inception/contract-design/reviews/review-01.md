## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T00:50:00Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261225-interromper-processament/inception/contract-design/contract-summary.md > C2, regra "exportação da planilha e estatística só acontecem depois de begin_commit verdadeiro" | O ponto sem volta só é exigido para planilha e estatística. Uma leitura de imagem (e uma leitura de notas sem nenhum registro) não exporta nada, então pode chamar `finish(completed)` sem `begin_commit`. Um pedido que chegue entre o fim da leitura e o `finish` recebe `accepted=true`, mas o processamento termina como concluído e mostra o resultado, contra FR2.2 e FR2.3. A U1 entrega o gerenciador e a U2 o usa para imagem, e cada uma pode resolver isso de um jeito. | Escrever em C2 que todo processamento, de notas ou imagem, com ou sem registros, chama `begin_commit` antes de `finish(completed)`, e que `false` obriga a `finish(cancelled)` sem resultado. Dizer também o que vale se a leitura falhar depois de um pedido aceito (`failed` ou `cancelled`), e que C1 exige o mesmo da versão Rust. | New |
| R-02 | Major | aidlc/spaces/default/intents/261225-interromper-processament/inception/contract-design/contract-summary.md > C1, rotas `/api/system/reboot` e `/api/system/shutdown` e "Comportamento nas falhas (C1)" | O contrato diz que as rotas respondem na hora e agem depois, sem prazo máximo, mas não diz como a página sabe que a ação aconteceu. A página atual desiste de esperar a nova instância após 30 s (`src/webapp.py`, `waitForNewInstance`) e, no Encerrar, anuncia "Servidor finalizado" e fecha a janela assim que recebe a resposta. Com a parada demorada, mostraria falha ou encerramento que ainda não ocorreu (NFR7). `interrupting_job` não tem tipo definido. `wait_idle` só "retorna quando não há job ativo", sem definir o que é "a parada falhar" nem quando `app_action_error` é limpo. | Fixar a sequência da página: enquanto `current.app_action` estiver preenchido, continuar consultando sem prazo. O prazo do reinício só começa quando o servidor deixa de responder, e a prova é um `boot_id` diferente em `/api/system/health`. O encerramento só é anunciado quando o servidor deixa de responder. Definir o tipo de `interrupting_job`, os casos que preenchem `app_action_error` e quando ele volta a nulo. | New |
| R-03 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/inception/contract-design/contract-summary.md > C1, `/api/process/cancel/{job_id}` e item `accepted=false` | Não está dito o que vale `accepted` num pedido repetido durante `cancelling` ou depois de `cancelled`. Pela regra escrita, um job já `cancelled` (interrompido por outra janela) responde `accepted=false`, e a página mostraria "O processamento terminou antes de ser interrompido". Na gravação final o status continua `running`, então a página precisa seguir consultando antes de mostrar o resultado. | Acrescentar uma tabela por estado (queued, running em processing, running em writing, cancelling, cancelled, completed, failed) com `accepted`, `status` e o que a página faz. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| Nenhuma ferramenta de validação listada na etapa | Não executado | A conferência foi manual, contra `src/webapp.py`, `rust/src/web.rs` e `rust/src/ocr.rs`. As rotas existentes e a assinatura de `process_image_bytes` conferem com o código. |

### Summary

O contrato está implementável e coerente com as partes e suas dependências. Antes de aprovar, vale fechar a corrida entre o pedido de interrupção e o término sem exportação, e a forma como a página confirma que Reiniciar ou Encerrar aconteceram.
