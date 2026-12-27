# Plano de Bolts

Um **Bolt** é uma rodada de construção de um pedaço do trabalho, que termina em algo que funciona. Há um Bolt por parte, um de cada vez.

Fontes: [requisitos](../requirements-analysis/requirements.md) (`requirements`), [histórias](../user-stories/stories.md) (`stories`), [telas](../refined-mockups/mockups.md) (`mockups`), [componentes](../domain-design/components.md) (`components`), [partes](../units-generation/unit-of-work.md) (`unit-of-work`), [dependências](../units-generation/unit-of-work-dependency.md) (`unit-of-work-dependency`), [histórias por parte](../units-generation/unit-of-work-story-map.md) (`unit-of-work-story-map`), [contratos](../contract-design/contract-summary.md) (`contract-summary`), [práticas](../practices-discovery/team-practices.md) (`team-practices`) e [respostas](delivery-planning-questions.md).

## Ordem

| # | Parte | Pronto quando | O que vai mostrar | Demonstração |
|---|---|---|---|---|
| 1 | U1 `u1-interromper-notas-python` (fatia inicial de ponta a ponta) | US1.1 e US1.3 (notas) em Python, com testes que provam a parada | A parada cooperativa e o ponto sem volta funcionam nos modos sequencial e paralelo | Iniciar uma leitura de notas, interromper pelo botão, ver que nenhum arquivo novo começa e nenhuma planilha é gravada |
| — | Teste rápido da biblioteca de leitura de imagem | As duas imagens de exemplo lidas em Rust no Mac, ou o motivo de não ser possível | Se a U4 é viável | Resultado do teste; se falhar, a decisão é sua antes de seguir |
| 2 | U2 `u2-python-restante` | US1.2, US1.3 (dividendos), US2.1, US2.2, US3.1 e US3.2 em Python | O mesmo gerenciador serve a dividendos, outra aba, recarga, reinício e encerramento | Interromper dividendos, recarregar a página, reiniciar com processamento ativo |
| 3 | U3 `u3-rust-interromper-reiniciar` | O mesmo comportamento em Rust, ordenação por data igual à do Python | O contrato de rotas serve às duas versões | As demonstrações 1 e 2 na versão Rust |
| 4 | U4 `u4-rust-ocr-mac-linux` | US4.1 no Mac e no Linux | Leitura local com resultado igual ao do Python | Ler `image 01.png` e `image 02.png` |
| 5 | U5 `u5-documentacao-entrega` | US5.1 e US5.2; senha fora do repositório; changelog, documentação, screenshots e tag | A entrega está completa | Screenshots do botão e a documentação |

## Pontos abertos levados para a construção

- Do contrato: R-01, todo processamento chama o ponto sem volta antes de concluir (U1, U2, U3); R-02, a página confirma o reinício ou encerramento sem prazo fixo (U2, U3); R-03, resposta a pedido repetido de interrupção (U1, U2, U3).
- A tela da aba de dividendos em Python fica com a U2.
- A U1 define os parciais e a estatística quando parada; a U2 decide como tratar a rota `POST /api/process`, conforme o contrato.
- A automação no GitHub (Windows, Mac e Linux) e a cobertura em Rust são montadas na etapa de CI, antes do pull request.

## Verificação de cada Bolt

```
src/.venv/bin/python -m pytest tests --cov=src --cov-report=xml && src/.venv/bin/diff-cover coverage.xml --compare-branch=main --fail-under=80 && cargo test --manifest-path rust/Cargo.toml
```

A primeira tarefa da U1 é instalar em `src/.venv` as dependências de `resouces/requirements.txt`, mais `diff-cover`, `pytest-timeout` e `playwright`. O comando não cobre o teste da página Rust (`node --test`, Node não instalado), a cobertura em Rust, o Windows e o Linux.

## Integração

Tudo se junta em `feature/interromper-execucao`; um único pull request leva ao `main`. O `main` é trazido ao branch antes da U3.
