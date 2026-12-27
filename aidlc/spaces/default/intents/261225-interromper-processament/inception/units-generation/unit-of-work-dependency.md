# Dependências entre as partes

Fontes: [partes](unit-of-work.md), [componentes](../domain-design/components.md) (`components`), [decisões](../domain-design/decisions.md) (`decisions`), [requisitos](../requirements-analysis/requirements.md) (`requirements`) e [histórias](../user-stories/stories.md) (`stories`).

## Grafo

```
U1 -> U2 -> U3 -> U4 -> U5
```

Texto: U2 depende de U1; U3 depende de U2 (decisão do planejamento da entrega: Python primeiro); U4 depende de U3 (ordem aprovada no planejamento da entrega); U5 depende de U2, U3 e U4; só a U1 não depende de ninguém.

## Edge block

```yaml
units:
  - name: u1-interromper-notas-python
    kind: service
    depends_on: []
  - name: u2-python-restante
    kind: service
    depends_on: [u1-interromper-notas-python]
  - name: u3-rust-interromper-reiniciar
    kind: service
    depends_on: [u2-python-restante]
  - name: u4-rust-ocr-mac-linux
    kind: library
    depends_on: [u3-rust-interromper-reiniciar]
  - name: u5-documentacao-entrega
    kind: packaging
    depends_on: [u2-python-restante, u3-rust-interromper-reiniciar, u4-rust-ocr-mac-linux]
```

## Fatia inicial

A primeira parte na ordem é a U1, que roda sozinha de ponta a ponta: do botão à prova de que o processamento parou.

## Integração

- U1 e U2 compartilham o gerenciador de processamentos em Python e a página `src/webapp.py`.
- U3 e U4 compartilham a leitura de dividendos em Rust: a U3 chama a função de leitura e a U4 a implementa no Mac e no Linux, sem mudar sua assinatura.
- As duas cópias da página seguem os mesmos textos, definidos nas telas.

## Trabalho paralelo

Tecnicamente, a U4 não precisa do código das outras partes. A dependência em U3 registra só a ordem escolhida: uma parte de cada vez, com a U4 depois da U3.
