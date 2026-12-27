# Contratos entre as partes: interromper o processamento

Fontes: [partes](../units-generation/unit-of-work.md) (`unit-of-work`), [dependências](../units-generation/unit-of-work-dependency.md) (`unit-of-work-dependency`), [componentes](../domain-design/components.md) (`components`), [requisitos](../requirements-analysis/requirements.md) (`requirements`) e [respostas](contract-design-questions.md).

U1 a U5 são as partes definidas em `unit-of-work`.

## Contratos

| # | Quem fornece | Quem usa | Mecanismo | Dono |
|---|---|---|---|---|
| C1 | U1 (notas) e U2 (restante), em Python; U3 repete em Rust | Página no navegador; externo: quem chamar o servidor local | HTTP com JSON | U1; acréscimos de dividendos, processamento atual e sistema: U2 |
| C2 | U1 | U2 | Chamada dentro do programa (Python) | U1 |
| C3 | U4 | U3 | Chamada dentro do programa (Rust) | U3 define, U4 implementa |
| C4 | U2 e U3 | U5 | Modo demonstração | U5 pede, U2 e U3 implementam |

## C1. API HTTP do servidor local

Um contrato só para as duas versões (Q1). Só há acréscimos ao que existe; a exceção é o fim da recusa de Reiniciar com processamento ativo (Q2, Q5).

```yaml
openapi: 3.0.3
info: {title: Extrator de notas - servidor local, version: "1"}
paths:
  /api/process/start:
    post:
      description: Existente. Inicia a leitura de notas enviadas (multipart, como hoje).
      responses:
        "200": {description: "{job_id, total_files}"}
        "400": {description: Nenhum arquivo válido}
        "409": {$ref: "#/components/responses/Recusado"}
  /api/process/input/start:
    post:
      description: Existente. Inicia a leitura da pasta de entrada.
      responses:
        "200": {description: "{job_id, total_files}"}
        "400": {description: Nenhum PDF na pasta}
        "404": {description: Pasta não encontrada}
        "409": {$ref: "#/components/responses/Recusado"}
  /api/process-image/start:
    post:
      description: Nova (U2). Inicia a leitura de uma imagem como processamento (multipart file, payment_date).
      responses:
        "200": {description: "{job_id, total_files: 1}"}
        "400": {description: Não é uma imagem}
        "409": {$ref: "#/components/responses/Recusado"}
  /api/process-image:
    post:
      description: Existente, responde no fim. Obedece um processamento por vez e pode ser interrompida.
      responses:
        "200": {description: "Resultado de imagem, ou {job_id, status: cancelled} se interrompido"}
        "400": {description: Imagem inválida}
        "409": {$ref: "#/components/responses/Recusado"}
        "500": {description: "{detail} com o motivo da falha de leitura"}
  /api/process:
    post:
      description: Existente, responde no fim. Obedece um processamento por vez e pode ser interrompida (Q4).
      responses:
        "200": {description: "Resultado de notas, ou {job_id, status: cancelled} se interrompido"}
        "400": {description: Nenhum arquivo}
        "409": {$ref: "#/components/responses/Recusado"}
        "500": {description: "{detail}"}
  /api/process/current:
    get:
      description: >
        Nova (U2). O processamento mais recente desde que o servidor subiu, ativo ou terminado.
        A página consulta ao abrir e antes de Processar, Reiniciar e Encerrar (Q3).
      responses:
        "200":
          content:
            application/json:
              schema:
                type: object
                properties:
                  job: {allOf: [{$ref: "#/components/schemas/Job"}], nullable: true}
                  app_action: {type: string, enum: [reboot, shutdown], nullable: true}
                  app_action_error: {type: string, nullable: true}
  /api/process/status/{job_id}:
    get:
      responses:
        "200": {content: {application/json: {schema: {$ref: "#/components/schemas/Job"}}}}
        "404": {description: Job não encontrado}
  /api/process/cancel/{job_id}:
    post:
      description: Pede a interrupção. Repetir o pedido é seguro.
      responses:
        "200":
          description: >
            {job_id, status, accepted, message}. accepted=true com status cancelling quando o pedido vale.
            accepted=false quando o processamento concluiu, falhou ou já está na gravação final; o status não muda.
            Pedido repetido com status cancelling ou cancelled responde accepted=true, sem mudar o status.
        "404": {description: Job não encontrado}
  /api/system/reboot:
    post:
      responses:
        "200": {description: "{status: rebooting, boot_id, message, interrupting_job}"}
        "403": {description: Não habilitado}
        "409": {description: "Já há a outra ação do sistema pendente (acréscimo da U2)"}
  /api/system/shutdown:
    post:
      responses:
        "200": {description: "{status: shutting_down, message, interrupting_job}"}
        "403": {description: Não habilitado}
        "409": {description: "Já há a outra ação do sistema pendente (acréscimo da U2)"}
components:
  responses:
    Recusado:
      description: >
        {detail, job_id?}. Já há um processamento em andamento, ou a aplicação está reiniciando ou encerrando.
  schemas:
    Job:
      type: object
      properties:
        job_id: {type: string}
        kind: {type: string, enum: [notes, image], description: novo}
        phase: {type: string, enum: [processing, writing], description: "novo; em writing a parada não vale"}
        status: {type: string, enum: [queued, running, cancelling, cancelled, completed, failed]}
        message: {type: string}
        current_file: {type: string}
        workers: {type: integer}
        active_files: {type: array, items: {type: string}}
        worker_states: {type: array, items: {type: object}}
        processed_files: {type: integer}
        failed_files: {type: integer}
        total_files: {type: integer}
        progress_percent: {type: integer}
        elapsed_seconds: {type: number}
        eta_seconds: {type: number, nullable: true}
        result: {type: object, nullable: true, description: "nulo quando cancelled; para image: {message, records_extracted, sheets_text, preview_rows}"}
        error: {type: string, nullable: true}
```

### Comportamento nas falhas (C1)

- Não há prazo máximo para a parada; a página continua consultando enquanto o status for `cancelling`.
- Se o pedido de interrupção falhar (rede ou erro), a página avisa que o processamento continua e permite tentar de novo. Não há repetição automática.
- `accepted=false` por gravação final ou término leva a página a mostrar o resultado e "O processamento terminou antes de ser interrompido".
- Reiniciar e Encerrar respondem na hora e agem só depois da parada (Q5). Do pedido em diante, novos inícios são recusados. Se a parada ou o reinício falhar, a aplicação não age, volta a aceitar inícios e informa o motivo em `app_action_error`.
- Um `cancelling` termina em `cancelled`. Só vai para `failed` se o próprio encerramento da parada der erro inesperado (acréscimo da U2).
- Um processamento `cancelled` não tem planilha, resultado nem estatística (`requirements` FR2.3).
- As rotas de sistema mantêm as restrições de origem atuais.

## C2. Gerenciador de processamentos (Python, U1 para U2)

Corresponde ao ProcessingJobManager de `components`. A U2 usa estas operações; não altera o estado por fora.

```yaml
shared_contract: processing_job_manager
operations:
  start: {input: [kind, total_files], output: job_id, errors: [busy, app_stopping]}
  request_stop: {input: [job_id], output: accepted (bool), errors: [not_found]}
  stop_requested: {input: [job_id], output: bool, used_by: leitura, antes de cada arquivo}
  begin_commit: {input: [job_id], output: bool, rule: "sob o mesmo lock do sinal; falso se a parada foi pedida; depois de verdadeiro, request_stop devolve falso"}
  finish: {input: [job_id, status, result, error]}
  fail_stop: {input: [job_id, reason], rule: "U2; só de cancelling para failed, quando o encerramento da parada dá erro"}
  current: {output: "job mais recente ou nulo"}
  block_starts: {input: [reboot | shutdown]}
  unblock_starts: {input: [motivo_da_falha]}
  wait_idle: {output: "retorna quando não há job ativo"}
rules:
  - exportação da planilha e estatística só acontecem depois de begin_commit verdadeiro
  - quando parado, parciais e temporários do job são apagados antes de finish
```

A U1 entrega `start`, `request_stop`, `stop_requested`, `begin_commit` e `finish`. As demais podem ser acrescentadas pela U2 no mesmo componente.

## C3. Leitura de imagem em Rust (U4 para U3)

A assinatura atual é mantida.

```yaml
shared_contract: process_image_bytes
signature: "process_image_bytes(bytes: &[u8], payment_date: Option<&str>) -> Result<serde_json::Value, String>"
results:
  Ok: "{message, records_extracted, sheets_text, preview_rows}; records_extracted 0 significa imagem lida sem lançamentos"
  Err_imagem_invalida: "texto começa com 'Imagem inválida' (vira 400)"
  Err_leitura: "motivo legível (vira 500 ou job failed); nunca Ok vazio quando a leitura não pôde ser feita"
rules:
  - chamada bloqueante, sem sinal de parada; a U3 descarta o resultado se houve pedido
  - sem serviço externo
```

## C4. Modo demonstração (U2 e U3 para U5)

```yaml
shared_contract: modo_demo
activation: "WEBAPP_E2E_DEMO=1"
guarantees:
  - um processamento demo fica em andamento tempo suficiente para ser interrompido e fotografado
  - a interrupção segue os mesmos estados de C1
  - sem PDFs reais
```

## Regras de dono e mudança

- O dono de cada contrato é o da tabela. Mudança que quebre quem usa é combinada antes e altera este documento e as duas versões juntas.
- Acréscimos são seguros: a página ignora campos desconhecidos.
- Não há número de versão nas rotas: página e servidor são entregues juntos.
- Textos da tela seguem as telas detalhadas; este contrato fixa rotas, campos e estados.
- A U3 implementa C1 como escrito aqui, sem esperar o código Python pronto.

## Perguntas em aberto

| Contrato | Pergunta | Bloqueia |
|---|---|---|
| C1 | A U2 assume a tela da aba de dividendos em Python (sem dono na divisão aprovada) | U2 |
| C1, C3 | Em Rust os dividendos são ordenados pela data como texto; em Python, pela data. Igualar? | U3, U4 |
| C3 | Qual biblioteca e quais arquivos de modelo (origem e verificação) | U4 |
| Nenhum | Qual parte cria a automação no GitHub e mede a cobertura em Rust | U5 |
