# Especificação: leitura de imagens em Rust no Mac e no Linux (U4)

Fontes: [partes](../../../inception/units-generation/unit-of-work.md) (`unit-of-work`), [histórias por parte](../../../inception/units-generation/unit-of-work-story-map.md) (`unit-of-work-story-map`), [histórias](../../../inception/user-stories/stories.md) (`stories`), [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [componentes](../../../inception/domain-design/components.md) (`components`) e [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`). Regras em [rules.md](rules.md) e dados em [entities.md](entities.md).

Implementa US4.1. A assinatura de `process_image_bytes` (contrato C3) não muda; interromper continua como na U3.

## Fluxo: preparar (uma vez)

1. A pessoa roda o comando de preparação no Mac ou no Linux.
2. Cada arquivo é baixado, conferido e guardado (BR3.1, BR3.2).
3. O dicionário é gerado a partir do modelo de reconhecimento.

## Fluxo: ler uma imagem

1. Validar a imagem (BR2.1).
2. Carregar o motor na primeira leitura e reaproveitar; falha de carga não fica guardada (BR2.2).
3. Ler e montar o texto (BR1.1, BR1.2).
4. Interpretar os lançamentos (BR1.3).
5. Devolver o resultado ou o motivo da falha (BR2.1, BR2.3).

```mermaid
flowchart TD
  A[imagem] --> B{válida?}
  B -- não --> E[erro: Imagem inválida]
  B -- sim --> C{motor carrega e lê?}
  C -- não --> F[erro com o motivo]
  C -- sim --> D[lançamentos, que podem ser zero]
```

Texto: só uma leitura bem-sucedida pode terminar com zero lançamentos.

## Para o código e os testes

- Comando: `cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr`.
- Pasta: `rust/ocr-assets/`, achada a partir da raiz do projeto (a mesma que a configuração já usa), igual para o comando e para a aplicação; a variável `EXTRATOR_OCR_DIR` a troca (usada nos testes de falha). Entra no `.gitignore`.
- ONNX Runtime 1.23.2 das releases da Microsoft: `osx-x86_64`, `osx-arm64`, `linux-x64` e `linux-aarch64` (`.tgz`). Para cada sistema o código guarda o hash do pacote (conferido no download) e o da biblioteca extraída (conferido antes de pôr no lugar e antes de carregar).
- O dicionário é gravado por arquivo temporário e conferido contra um hash fixo, como os demais.
- O motor carrega a biblioteca pelo caminho absoluto da pasta preparada (`OcrRuntime::load_from`), nunca a que houver no sistema.
- Se a leitura entrar em pânico, vira erro com motivo, o motor é descartado e a próxima leitura o carrega de novo.
- O teste das duas imagens exige a preparação feita: sem ela, falha com a instrução, em vez de ser pulado.
- A automação no GitHub (etapa posterior) precisa rodar a preparação antes dos testes.
- A preparação e o novo requisito vão para a documentação (U5).
- Linux e Mac Apple Silicon não foram testados até aqui.

## Resumo das regras

Leitura: BR1.1 a BR1.3. Falhas: BR2.1 a BR2.3. Preparação e biblioteca: BR3.1 a BR3.3.
