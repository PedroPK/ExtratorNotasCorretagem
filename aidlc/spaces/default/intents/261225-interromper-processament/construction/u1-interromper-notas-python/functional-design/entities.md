# Entidades: interromper notas (U1)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [componentes](../../../inception/domain-design/components.md) (`components`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`) e [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`).

```yaml
entities:
  - name: ProcessingJob
    description: Um processamento, guardado em memória enquanto o servidor roda
    attributes:
      - {name: job_id, type: texto, required: true, unique: true}
      - {name: kind, type: enum, allowed: [notes, image], default: notes, required: true}
      - {name: status, type: enum, allowed: [queued, running, cancelling, cancelled, completed, failed], default: queued, required: true}
      - {name: phase, type: enum, allowed: [processing, writing], default: processing, required: true}
      - {name: stop_requested, type: booleano, default: false, required: true, note: "hoje cancel_requested; o nome interno pode ser mantido"}
      - {name: total_files, type: inteiro, min: 0, required: true}
      - {name: processed_files, type: inteiro, min: 0, default: 0, required: true}
      - {name: result, type: objeto, required: false, note: "só quando completed"}
      - {name: error, type: texto, required: false, note: "só quando failed"}
      - {name: message, type: texto, required: true, note: "texto mostrado na tela; leva o aviso de arquivo que sobrou; finish o recebe"}
    constraints:
      - no máximo um job ativo (queued, running ou cancelling)
      - stop_requested e phase mudam sob o mesmo lock
    relationships: []
```

Um job interrompido não deixa registro de estatísticas ([respostas](functional-design-questions.md)). Há uma só entidade. Ela pertence ao gerenciador de processamentos; a U2 acrescenta o uso para imagens.
