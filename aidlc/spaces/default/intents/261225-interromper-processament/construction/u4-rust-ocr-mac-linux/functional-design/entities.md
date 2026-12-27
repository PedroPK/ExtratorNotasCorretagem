# Dados: leitura de imagens em Rust no Mac e no Linux (U4)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`) e [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`). Regras em [rules.md](rules.md).

```yaml
entities:
  - name: OcrAsset
    attributes:
      - {name: name, type: string, required: true, unique: true}
      - {name: role, type: enum, allowed: [detection, recognition, orientation, dictionary, runtime], required: true}
      - {name: source_url, type: string, constraints: "ausente no dicionário, que é gerado do modelo de reconhecimento"}
      - {name: sha256, type: string, constraints: "obrigatório para o que é baixado"}
      - {name: platform, type: enum, allowed: [any, macos-x86_64, macos-arm64, linux-x86_64, linux-arm64], required: true}
  - name: TextLine
    attributes:
      - {name: text, type: string, required: true}
      - {name: left, type: number, required: true}
      - {name: top, type: number, required: true}
```

Resumo: a lista de arquivos, endereços e hashes fica no código. Os arquivos baixados ficam numa pasta local, fora do controle de versão.
