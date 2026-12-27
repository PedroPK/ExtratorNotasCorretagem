# Rascunhos de tela: interromper o processamento

Fontes: [intenção aprovada](../intent-capture/intent-statement.md) (`intent-statement`), [escopo](../scope-definition/scope-document.md) (`scope-document`), [lista priorizada](../scope-definition/intent-backlog.md) (`intent-backlog`) e [respostas sobre as telas](rough-mockups-questions.md).

As telas valem para as versões Python e Rust. Os desenhos mostram só as partes que mudam e usam texto sem acentos por limitação do formato; na aplicação, os textos têm acentos. Os textos são propostas, a refinar na etapa de telas detalhadas.

## Organização da tela

- Abas: Notas de corretagem e Extrato de dividendos (sem mudança).
- Painel de status: estado atual, progresso e mensagens (novos estados).
- Formulário: botão de processar e, durante o processamento, o botão de interromper (novo).
- Ações da aplicação: Reiniciar e Encerrar (passam a pedir confirmação durante um processamento).
- Resultados: a tabela anterior volta após uma interrupção (novo).

## Tela 1: sem processamento

O botão de interromper não aparece. Reiniciar e Encerrar funcionam como hoje, sem a nova confirmação.

```
+--------------------------------------------------------------+
| [Notas de corretagem]  [Extrato de dividendos]               |
+--------------------------------------------------------------+
| Status: Aguardando notas                                     |
+--------------------------------------------------------------+
| Ano [____]  Ticker [______]  Ordem [Nome]                    |
| [Processar notas]                                            |
|                                                              |
| [Limpar]  [Reiniciar aplicacao]  [Encerrar aplicacao]        |
+--------------------------------------------------------------+
```

Acessibilidade: título principal h1; região main; entrada por teclado nas abas.

## Tela 2: processamento em andamento

O botão **Interromper processamento** aparece ao lado do botão de processar, que fica desativado.

```
+--------------------------------------------------------------+
| Status: Processando                                          |
| 12 / 40 arquivos                                         30% |
| [##########------------------------]                         |
+--------------------------------------------------------------+
| [Processar notas (desativado)]  [Interromper processamento]  |
|                                                              |
| [Limpar (desativado)]                                        |
| [Reiniciar aplicacao]  [Encerrar aplicacao]                  |
+--------------------------------------------------------------+
```

Na aba Extrato de dividendos, o botão aparece da mesma forma, ao lado de **Processar imagem**.

Acessibilidade: título principal h1; região main; o botão de interromper vem logo depois do de processar na ordem do teclado, e sua chegada é anunciada junto do status.

## Tela 3: confirmação para interromper

```
+--------------------------------------------------------------+
| Interromper o processamento?                                 |
|                                                              |
| Os resultados parciais serao descartados.                    |
| Os resultados anteriores serao mantidos.                     |
|                                                              |
| [Continuar processando]          [Interromper processamento] |
+--------------------------------------------------------------+
```

O processamento continua enquanto a pergunta está aberta. Se ele terminar nesse meio-tempo, a pergunta se fecha e o resultado é mostrado normalmente.

Acessibilidade: título h2; região de diálogo; o foco começa em **Continuar processando**, Esc equivale a essa opção e, ao fechar, o foco volta ao botão que abriu a pergunta.

## Tela 4: confirmação para reiniciar ou encerrar

Aparece somente quando há um processamento em andamento.

```
+--------------------------------------------------------------+
| Ha um processamento em andamento                             |
|                                                              |
| Encerrar a aplicacao vai interrompe-lo.                      |
| Os resultados parciais serao descartados.                    |
|                                                              |
| [Continuar processando]          [Interromper e encerrar]    |
+--------------------------------------------------------------+
```

Para Reiniciar, o texto fala em reiniciar e o botão é **Interromper e reiniciar**.

Acessibilidade: iguais às da Tela 3.

## Tela 5: interrompendo

Mostrada desde a confirmação até a parada efetiva. Um segundo clique não é possível.

```
+--------------------------------------------------------------+
| Status: Interrompendo                                        |
| Aguarde. Parando a atividade em andamento...                 |
+--------------------------------------------------------------+
| [Processar notas (desativado)]  [Interrompendo... (desat.)]  |
+--------------------------------------------------------------+
```

Acessibilidade: título principal h1; região main; a mudança de status é anunciada a leitores de tela.

## Tela 6: processamento interrompido

A tela só mostra este estado depois que a atividade parou de fato.

```
+--------------------------------------------------------------+
| Status: Interrompido                                         |
| Processamento interrompido. Parciais descartados.            |
+--------------------------------------------------------------+
| Ano [____]  Ticker [______]  Ordem [Nome]                    |
| [Processar notas]                                            |
+--------------------------------------------------------------+
| Resultado anterior ao processamento interrompido             |
| Data        Operacao  Ativo   Quantidade                     |
| 10/03/2024  C         PSSA3   100                            |
| [Copiar linhas filtradas]  [Baixar planilha]                 |
+--------------------------------------------------------------+
```

- O rótulo da tabela deixa claro que os dados não vêm do processamento interrompido.
- Sem resultado anterior, a área da tabela não aparece e o status diz que não há resultado anterior.
- O botão de processar volta a ficar disponível.

Acessibilidade: título principal h1; região main; o foco vai para o botão de processar.

## Tela 7: falha ao interromper

```
+--------------------------------------------------------------+
| Status: Erro                                                 |
| Nao foi possivel interromper. O processamento continua.      |
+--------------------------------------------------------------+
| [Processar notas (desativado)]  [Interromper processamento]  |
+--------------------------------------------------------------+
```

O botão volta a ficar disponível para nova tentativa. Em Reiniciar ou Encerrar, a ação não prossegue e a mesma mensagem é exibida.

Acessibilidade: título principal h1; região main; o erro é anunciado e indicado por texto, não só por cor.

## Telas estreitas

Os botões se empilham na mesma ordem: processar, interromper e, depois, as demais ações.

## Assumptions & Open Questions

- [assumption] Os filtros e arquivos selecionados permanecem preenchidos depois da interrupção, para facilitar recomeçar.
- [assumption] A tabela anterior que volta é a que estava na tela quando o processamento interrompido começou.
- Pergunta em aberto: se a página for recarregada durante um processamento, ela deve voltar a mostrar o andamento e o botão de interromper? A definir nos requisitos.
- Pergunta em aberto: por quanto tempo o estado **Interrompendo** pode durar antes de avisar a pessoa. Depende do tempo máximo, ainda não definido no escopo.
