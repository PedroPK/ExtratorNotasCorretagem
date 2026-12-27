# Avaliação de viabilidade

## Contexto

A [intenção aprovada](../intent-capture/intent-statement.md) exige interromper o processamento nas versões Python e Rust, descartar resultados parciais e preservar resultados anteriores. As [respostas de viabilidade](feasibility-questions.md) incluem Windows, Mac e Linux.

## Avaliação

**Viabilidade preliminar: condicionada à investigação e aos testes.** Existem mecanismos de solicitação de cancelamento nas duas versões, mas sua presença não comprova que todas as atividades param nem que os resultados anteriores sobrevivem à interrupção. A documentação informa que o reinício em Rust ainda não reinicia o processo e que seu OCR de dividendos usa o mecanismo do Windows.

## Pontos a verificar

- Confirmar, separadamente em cada versão e sistema operacional, a parada efetiva e o comportamento dos comandos de interromper, reiniciar e encerrar.
- Verificar como o processamento concorrente e eventuais operações em andamento respondem à interrupção.
- Verificar como garantir o descarte de resultados parciais sem alterar resultados anteriores.
- Avaliar os limites de compatibilidade existentes, inclusive OCR em Rust, sem presumir que já há suporte equivalente entre plataformas.
- Confirmar o tempo de interrupção atingível; não foi definido um prazo máximo.

## Fontes

- [Intenção aprovada](../intent-capture/intent-statement.md) e [respostas](feasibility-questions.md).
- [Documentação do projeto](../../../../../../../README.md).
- Código existente: `src/webapp.py`, `src/orchestration.py`, `rust/src/web.rs` e `rust/src/orchestration.rs`.
