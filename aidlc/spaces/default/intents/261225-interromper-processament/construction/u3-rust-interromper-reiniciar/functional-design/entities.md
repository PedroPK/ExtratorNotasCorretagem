# Dados: interromper, reiniciar e encerrar em Rust (U3)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`) e [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`). Regras em [rules.md](rules.md).

Os mesmos dados da versão Python, agora com tipos próprios no lugar do JSON solto.

```yaml
entities:
  - name: ProcessingJob
    attributes:
      - {name: job_id, type: string, required: true, unique: true}
      - {name: kind, type: enum, allowed: [notes, image], required: true}
      - {name: status, type: enum, allowed: [queued, running, cancelling, cancelled, completed, failed], default: queued}
      - {name: phase, type: enum, allowed: [processing, writing], default: processing}
      - {name: cancel_requested, type: boolean, default: false}
      - {name: message, type: string}
      - {name: started_at, type: instant}
      - {name: total_files, type: integer, min: 0}
      - {name: processed_files, type: integer, min: 0}
      - {name: failed_files, type: integer, min: 0}
      - {name: current_file, type: string}
      - {name: workers, type: integer, min: 0}
      - {name: active_files, type: list of string}
      - {name: worker_states, type: list of object}
      - {name: result, type: object, constraints: "nulo quando cancelled"}
      - {name: error, type: string}
    constraints:
      - Só há um job com status queued, running ou cancelling.
  - name: AppAction
    attributes:
      - {name: app_action, type: enum, allowed: [reboot, shutdown], required: false}
      - {name: app_action_error, type: string, required: false}
      - {name: boot_id, type: string, required: true}
    relationships:
      - {to: ProcessingJob, cardinality: "0..1 a 0..1", direction: "a ação espera o job ativo terminar"}
```

Resumo: um job ativo por vez e, à parte, a ação do sistema pendente. Tudo em memória.
