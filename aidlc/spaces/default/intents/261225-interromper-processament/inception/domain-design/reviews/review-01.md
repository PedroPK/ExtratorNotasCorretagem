## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T00:36:04Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261225-interromper-processament/inception/domain-design/components.md > componentes ProcessingJobManager e NotesExtraction (behaviour) | O desenho diz que o gerenciador "não grava estatística" e "apaga parciais" ao parar, e que NotesExtraction só ganha a consulta ao sinal e "não exporta". No código, quem grava a estatística é a própria leitura, com status `cancelled` (`src/orchestration.py`, fim de `analisar_pasta_orquestrada`; o caminho sequencial em `src/extratorNotasCorretagem.py`; `rust/src/pipeline.rs` e `rust/src/orchestration.rs`). Os parciais ficam em `resouces/output/jobs/<id>`, com um id criado dentro da leitura, que o gerenciador não conhece. Implementado como está, o processamento interrompido entra no painel e os parciais ficam em disco, contra FR2.3 e AC1.1.4. | Atribuir a NotesExtraction, nas duas versões e nos dois modos, a regra de não gravar estatística quando parada e de apagar o próprio diretório de parciais (ou receber o id do gerenciador, ou devolver o caminho). Dizer também se a CLI mantém o comportamento atual. | New |
| R-02 | Major | aidlc/spaces/default/intents/261225-interromper-processament/inception/domain-design/components.md > ProcessingJobManager (behaviour e entidade ProcessingJob) | "Durante a gravação final, a parada não se aplica", mas não há estado nem regra que marque quando a gravação começa. Hoje a exportação é chamada pela camada web, depois que a leitura retorna e já gravou a estatística (`src/webapp.py` `_build_processing_result`; `rust/src/web.rs` `run_processing`). Um pedido que chega durante o último arquivo, ou entre o fim da leitura e a exportação, pode ser tratado de dois modos: interrompido com a estatística já gravada como concluída, ou planilha gravada apesar do pedido aceito antes dela (FR2.3, FR2.5, AC1.1.7). | Definir um único ponto de decisão no gerenciador: sob o mesmo lock do sinal, passar de `processando` para `gravando` somente se não houver pedido de parada; pedidos depois disso são respondidos como "terminou antes". Gravar planilha e estatística só depois desse ponto e dizer qual componente faz cada gravação. | New |
| R-03 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/inception/domain-design/components.md > ApplicationLifecycle (behaviour) e dependência para ProcessingJobManager | "Pede a parada e só age depois" não impede um novo início entre a parada e a saída do processo: outra aba ou janela pode iniciar um processamento, aceito porque o anterior já terminou, e o reinício ou encerramento o mata sem aviso. A dependência marcada como `sync` também não diz se a rota espera a parada, que não tem prazo máximo, ou se responde na hora e a página acompanha (inclusive a falha de AC2.1.5 e AC2.2.3). | Definir que o gerenciador recusa novos inícios a partir do pedido de reinício ou encerramento (e volta a aceitar se a ação falhar). Registrar que a rota responde na hora e que o andamento e a falha chegam pela consulta de estado, ou o contrário. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/inception/domain-design/components.md > ProcessingJobManager ("um processamento por vez") | As duas versões têm a rota síncrona `POST /api/process` (`src/webapp.py`, `rust/src/web.rs` `process_files`), que lê notas e exporta sem passar por nenhum job. O desenho não a cita; se ficar como está, ela inicia um segundo processamento, sem botão de interromper, e não é parada por Reiniciar ou Encerrar (FR5.1). | Decidir se a rota é removida, passa a usar o gerenciador (recusa quando houver um ativo) ou fica de fora, com o motivo registrado. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| Nenhuma ferramenta de validação indicada pela etapa além dos sensores automáticos | Não executado | Conferência manual do catálogo: dependências sem ciclo e `depends_on`/`dependents` simétricos; `traceability.json` cobre as dez histórias. |

### Summary

A divisão em componentes é coerente e sem ciclos, e pode seguir para implementação. Antes de aprovar, vale acertar quem deixa de gravar estatística e parciais ao parar e onde fica o ponto a partir do qual a parada já não se aplica.
