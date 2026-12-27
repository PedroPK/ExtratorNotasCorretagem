# Escopo: interromper o processamento

Fontes: [intenção aprovada](../intent-capture/intent-statement.md) (`intent-statement`), [avaliação de viabilidade](../feasibility/feasibility-assessment.md) (`feasibility-assessment`), [registro de restrições](../feasibility/constraint-register.md) (`constraint-register`) e [respostas sobre o escopo](scope-definition-questions.md).

## Objetivo

Permitir que quem processa notas de corretagem interrompa um processamento em andamento e comece outro sem esperar o fim do atual, nas versões Python e Rust.

## Incluído na entrega

| ID | Capacidade | Origem |
|---|---|---|
| S1 | Botão **Interromper Processamento**, disponível nas duas versões. | Intenção aprovada |
| S2 | Iniciar outro processamento depois da interrupção, sem esperar a conclusão normal do anterior. | Intenção aprovada |
| S3 | **Reiniciar a Aplicação** interrompe o processamento em andamento. | Intenção aprovada |
| S4 | **Encerrar a Aplicação** interrompe o processamento em andamento. | Intenção aprovada |
| S5 | Descartar os resultados parciais e manter os resultados anteriores. | Intenção aprovada |
| S6 | Testes que demonstrem que o processamento é de fato interrompido. | Intenção aprovada |
| S7 | Documentação com explicação e screenshots do novo botão, e changelog atualizado. | Intenção aprovada |
| S8 | Funcionamento em Windows, Mac e Linux. | Registro de restrições |

As capacidades S1 a S6 valem separadamente para a versão Python e para a versão Rust.

## Fora da entrega

- Integrações com sistemas externos além das que já existem, que devem continuar funcionando.
- Uso de conta ou serviço de nuvem específico.

Nenhuma outra exclusão foi definida. Pausar e retomar do ponto interrompido, ou guardar resultados parciais, não fazem parte do pedido: os resultados parciais são descartados.

## Ordem de trabalho

1. Versão Python.
2. Versão Rust.

A ordem define apenas implementação e validação. As duas versões fazem parte da mesma entrega.

## Como a entrega gera valor

| Momento | Hoje | Depois da entrega |
|---|---|---|
| A pessoa percebe que quer parar | Precisa esperar o processamento terminar. | Usa o botão de interromper. |
| O processamento para | Não há botão para isso na tela. | A atividade cessa e os resultados parciais são descartados. |
| Consulta aos resultados | Não se aplica. | Os resultados anteriores continuam disponíveis. |
| Novo início | Só depois do fim do processamento atual. | Pode começar outro em seguida. |
| Reiniciar ou encerrar a aplicação | A ação é bloqueada ou não garante a interrupção. | A ação interrompe o processamento e segue. |

## Critérios de sucesso do escopo

- Em cada versão, cada uma das três ações (interromper, reiniciar e encerrar) é verificada separadamente com um processamento em andamento.
- Depois da ação, o processamento interrompido não produz novos resultados.
- Os resultados existentes antes do processamento interrompido permanecem iguais.
- Depois de interromper, um novo processamento pode ser iniciado e concluído.

Os dois primeiros critérios respondem aos pontos R-01 e R-02 da [revisão da intenção](../intent-capture/reviews/review-01.md).

## Assumptions & Open Questions

- Pergunta em aberto: não há tempo máximo definido para a interrupção. A definir na etapa de requisitos.
- Pergunta em aberto: a documentação informa que o reinício da versão Rust ainda não reinicia o processo. É preciso decidir, nos requisitos, se esta entrega completa o reinício ou só garante a interrupção.
- Pergunta em aberto: a leitura de imagens de dividendos na versão Rust usa um mecanismo do Windows. Falta decidir como tratar esse limite no Mac e no Linux.
- Risco: a validação nos três sistemas depende de ambientes de teste para Windows, Mac e Linux, ainda não identificados.
