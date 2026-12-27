# Dados: restante do Python (U2)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`) e [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`). Regras em [rules.md](rules.md).

A U2 usa o mesmo job da U1 e acrescenta o estado de Reiniciar e Encerrar.

```yaml
entities:
  - name: ProcessingJob
    description: Um processamento de notas ou de imagem. No máximo um ativo por servidor.
    attributes:
      - {name: job_id, type: string, required: true, unique: true}
      - {name: kind, type: enum, allowed: [notes, image], required: true}
      - {name: status, type: enum, allowed: [queued, running, cancelling, cancelled, completed, failed], default: queued}
      - {name: phase, type: enum, allowed: [processing, writing], default: processing}
      - {name: cancel_requested, type: boolean, default: false}
      - {name: message, type: string}
      - {name: started_at, type: instant}
      - {name: total_files, type: integer, min: 0, constraints: "1 para imagem"}
      - {name: processed_files, type: integer, min: 0}
      - {name: current_file, type: string}
      - {name: workers, type: integer, min: 0}
      - {name: active_files, type: list of string}
      - {name: worker_states, type: list of object}
      - {name: result, type: object, constraints: "nulo quando cancelled"}
      - {name: error, type: string}
    constraints:
      - Todo job termina em cancelled, completed ou failed.
      - Só há um job com status queued, running ou cancelling.
  - name: AppAction
    description: Reiniciar ou Encerrar pedido e ainda não executado. Um por instância, só em memória.
    attributes:
      - {name: app_action, type: enum, allowed: [reboot, shutdown], required: false}
      - {name: app_action_error, type: string, required: false}
      - {name: boot_id, type: string, required: true, constraints: "muda a cada instância"}
    constraints:
      - Enquanto app_action tem valor, nenhum job começa.
    relationships:
      - {to: ProcessingJob, cardinality: "0..1 a 0..1", direction: "a ação espera o job ativo terminar"}
```

Resumo: o job ganha o tipo `image`. A ação do sistema é um dado separado, que bloqueia novos inícios e espera o job ativo.
