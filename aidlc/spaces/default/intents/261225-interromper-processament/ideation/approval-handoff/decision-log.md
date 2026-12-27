# Registro de decisões da ideação

As decisões D-01 a D-13 são da pessoa responsável pelo produto, identificada em [pessoas envolvidas](../intent-capture/stakeholder-map.md) (`stakeholder-map`).

## Decisões tomadas

| ID | Decisão | Origem |
|---|---|---|
| D-01 | Interromper permite começar outro processamento sem esperar o fim do atual. | [Intenção](../intent-capture/intent-statement.md) (`intent-statement`) |
| D-02 | Resultados parciais são descartados e os anteriores, mantidos. | Intenção |
| D-03 | A entrega abrange as versões Python e Rust, com testes, documentação, screenshots e changelog. | Intenção |
| D-04 | A entrega precisa funcionar em Windows, Mac e Linux. | [Restrições](../feasibility/constraint-register.md) (`constraint-register`) |
| D-05 | Não há nova integração, exigência de privacidade, restrição de orçamento ou serviço de nuvem adicional. | Restrições e [viabilidade](../feasibility/feasibility-assessment.md) (`feasibility-assessment`) |
| D-06 | Python primeiro, Rust depois, na mesma entrega. Todos os itens são indispensáveis. | [Escopo](../scope-definition/scope-document.md) (`scope-document`) e [lista priorizada](../scope-definition/intent-backlog.md) (`intent-backlog`) |
| D-07 | O botão aparece nas duas abas, ao lado do de processar, somente durante um processamento. | [Respostas sobre as telas](../rough-mockups/rough-mockups-questions.md), Q1 e Q2 |
| D-08 | Interromper pede confirmação. | Respostas sobre as telas, Q3 |
| D-09 | Reiniciar e Encerrar avisam e pedem confirmação durante um processamento. | Respostas sobre as telas, Q4 |
| D-10 | A tabela anterior volta à tela depois da interrupção, com um aviso. | Respostas sobre as telas, Q5 |
| D-11 | Os [rascunhos de tela](../rough-mockups/wireframes.md) (`wireframes`) foram aceitos com os seis pontos da revisão em aberto, a resolver nos requisitos e nas telas detalhadas. | [Respostas desta etapa](approval-handoff-questions.md), Q4 |
| D-12 | O trabalho segue com os riscos conhecidos registrados, a resolver nos requisitos e verificar por testes. | Respostas desta etapa, Q2 |
| D-13 | Os testes serão feitos nos três sistemas, em computadores ou máquinas virtuais disponíveis. | Respostas desta etapa, Q3 |

## Etapas não realizadas

| Etapa | Motivo |
|---|---|
| Pesquisa de mercado | Não fez parte deste trabalho; a iniciativa atende a um pedido direto. |
| Formação de equipe | O projeto é conduzido por uma única pessoa. |

## Decisões adiadas

A última coluna é uma proposta de onde decidir cada tema.

| ID | Tema | Onde decidir |
|---|---|---|
| P-01 | Tempo máximo para a interrupção e quando avisar a pessoa da demora. | Requisitos |
| P-02 | Completar ou não o reinício da versão Rust. | Requisitos |
| P-03 | Leitura de imagens de dividendos da versão Rust no Mac e no Linux. | Requisitos |
| P-04 | Recarregar a página durante um processamento. | Requisitos |
| P-05 | Aba de dividendos: se a leitura pode ser parada e quais são os estados da tela (R-01). | Requisitos e telas detalhadas |
| P-06 | Processamentos nas duas abas ao mesmo tempo (R-02). | Requisitos |
| P-07 | Estado de todos os botões ao interromper e após uma falha (R-03). | Telas detalhadas |
| P-08 | O que volta junto com a tabela anterior (R-04). | Requisitos e telas detalhadas |
| P-09 | Termos da tela em relação aos já usados (R-05). | Telas detalhadas |
| P-10 | Destino dos resultados anteriores ao reiniciar ou encerrar (R-06). | Requisitos |

Os códigos R-01 a R-06 são os da [revisão dos rascunhos](../rough-mockups/reviews/review-01.md).

## Premissas ainda não confirmadas

- [assumption] Os filtros e arquivos selecionados permanecem preenchidos depois da interrupção.
- [assumption] A tabela que volta é a que estava na tela quando o processamento interrompido começou.
