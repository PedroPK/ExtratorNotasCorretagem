## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T02:54:05Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | src/webapp.py > JavaScript `abandonSystemAction`, `watchSystemAction`, `followJob`/`showJobEnd`/`endJob` | O aviso "Não foi possível encerrar (reiniciar). Veja o log." pode sumir das duas abas. O acompanhamento da ação (`watchSystemAction`) e o do job (`pollJob`) consultam o servidor separadamente, a cada 700 ms. Se o primeiro vê `app_action_error` antes de o segundo ver o fim do job, `showJobEnd` escreve por cima do aviso na aba do job, e `endJob`, com `systemAction` já nulo, devolve à outra aba a mensagem anterior. Reproduzido no navegador com as rotas simuladas e essa ordem forçada: a aba Notas ficou "Erro / limpeza quebrou", a aba Dividendos voltou a "Selecione ou cole uma imagem..." e o anúncio virou "limpeza quebrou". Pelo código, o mesmo vale quando o processo auxiliar do reinício não pode ser criado: "Interrompido" substitui o aviso. A pessoa não fica sabendo que a ação foi cancelada (BR3.5, BR3.7). O teste de ponta a ponta da falha do reinício usa `job: null` e não cobre esse caso. | Fazer o aviso de falha da ação ser o último a ser escrito. Por exemplo, em `watchSystemAction`, esperar o acompanhamento do job terminar antes de chamar `abandonSystemAction`, ou guardar o aviso e reaplicá-lo depois de `showJobEnd` e `endJob`. Acrescentar um teste de ponta a ponta com um job ativo e `app_action_error`. | New |
| R-02 | Minor | src/webapp.py > `start_process_job` e `start_input_process_job`, chamada `worker.start()` | Se a criação da thread falhar, o job fica em `queued` para sempre. Novos processamentos recebem 409, e Reiniciar e Encerrar ficam presos em `wait_idle`, que não tem prazo: o pedido de parada deixa o job em `cancelling` e ninguém o executa. A rota `start_image_job` já trata esse caso. | Proteger `worker.start()` nas duas rotas como em `start_image_job`, encerrando o job como `failed`, e remover a pasta temporária no envio de arquivos. | New |
| R-03 | Minor | src/webapp.py > JavaScript `watchSystemAction` e `resumeSystemAction` | O acompanhamento não trata a resposta com `app_action` nulo e sem erro. Na página recarregada, o `boot_id` é lido depois de `/api/process/current`. Se o reinício terminar entre as duas leituras, ou se a leitura do `boot_id` falhar, a página espera sem fim, com todos os controles desativados (BR3.9, BR4.1). A janela de tempo é pequena. | Quando `current.app_action` vier nulo sem `app_action_error`, recarregar a página (ou reativar os controles). Outra opção é ler o `boot_id` antes do processamento atual. | New |
| R-04 | Minor | src/webapp.py > JavaScript `watchSystemAction`, `catch` que faz `break` | Uma única consulta com falha é tratada como servidor parado. No encerramento, a página anuncia "Servidor finalizado" mesmo que a leitura ainda esteja em curso. No reinício, o prazo de 30 s começa antes da hora (BR3.7). No uso local isso é improvável. | Exigir algumas falhas seguidas de `/api/system/health` antes de concluir que o servidor parou. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `src/.venv/bin/python -m pytest tests/test_system_actions.py tests/test_image_jobs.py tests/test_system_routes.py tests/e2e/test_interrupt_dividends_e2e.py tests/test_processing_jobs.py tests/test_interrupt_webapp.py tests/e2e/test_interrupt_notes_e2e.py tests/test_webapp.py` (comando de unit-test-instructions.md) | PASS: `96 passed, 3 warnings in 91.02s` | Confere com o número do code-summary.md. |
| Reprodução no navegador (servidor de demonstração na porta 8010, rotas simuladas, sem gravar arquivos; servidor encerrado ao final) | Aviso de falha da ação apagado | Confirma o achado Major. |
| Comando de verificação registrado (cobertura com diff-cover e cargo test) | Não executado, por instrução: regrava `docs/img/` e roda no checkpoint seguinte | A meta de 80% das linhas novas ou alteradas ainda não foi medida. `tests/e2e/test_webapp_e2e.py` e `tests/e2e/test_notes_table.py` também não foram executados. |

### Summary

No servidor, os pontos pedidos se confirmam na leitura do código e nos testes: falha durante a gravação cancela Reiniciar e Encerrar, as rotas antigas passam por `fail_stop` e `interrupting_job` traz o job ativo mesmo em gravação. O que a pessoa deve pesar antes de aprovar é a página, que pode apagar o aviso de que a ação foi cancelada.
