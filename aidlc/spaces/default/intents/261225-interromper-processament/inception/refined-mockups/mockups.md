# Telas detalhadas: interromper o processamento

Fontes: [rascunhos](../../ideation/rough-mockups/wireframes.md) (`wireframes`), [fluxos](../../ideation/rough-mockups/user-flow.md) (`user-flow`), [histórias](../user-stories/stories.md) (`stories`), [requisitos](../requirements-analysis/requirements.md) (`requirements`), [práticas](../practices-discovery/team-practices.md) (`team-practices`) e [respostas](refined-mockups-questions.md).

Vale igualmente para as duas cópias da página (`src/webapp.py` e `rust/assets/notes.html`). Os desenhos mostram só o que muda.

## Termos

Usar sempre **Interromper**, **Interrompendo** e **Interrompido**. O termo "Cancelado" deixa de aparecer (Q1).

## Estados dos controles

| Estado | Processar (aba que iniciou) | Processar (outra aba) | Interromper (as duas abas) | Limpar | Reiniciar / Encerrar |
|---|---|---|---|---|---|
| Sem processamento | Ativo | Ativo | Oculto | Ativo | Ativo, sem confirmação |
| Processando | Desativado | Desativado, com aviso | Ativo | Desativado | Ativo, pede confirmação |
| Confirmação aberta | Desativado | Desativado | Ativo, atrás do diálogo | Desativado | Ativo, atrás do diálogo |
| Interrompendo | Desativado | Desativado, com aviso | "Interrompendo..." desativado | Desativado | Desativado |
| Falha ao interromper | Desativado | Desativado, com aviso | Ativo, para tentar de novo | Desativado | Ativo, pede confirmação |
| Interrompido ou concluído | Ativo | Ativo | Oculto | Ativo | Ativo, sem confirmação |

## Tela A: processando (US1.1, US1.2)

```
| Status: Processando            12 / 40 arquivos  30% |
| [Processar notas (desat.)]  [Interromper processamento] |
| [Limpar (desat.)] [Reiniciar aplicação] [Encerrar aplicação] |
```

Em dividendos: "Lendo imagem..." sem barra de porcentagem, e o mesmo botão ao lado de **Processar imagem**.

## Tela B: outra aba (US3.1)

```
| Há um processamento em andamento na outra aba.          |
| [Processar imagem (desat.)]  [Interromper processamento] |
```

## Tela C: confirmar interrupção (US1.1, US1.2)

```
| Interromper o processamento?                            |
| Os resultados parciais serão descartados.               |
| O arquivo em leitura termina antes de parar.            |
| [Continuar processando]      [Interromper processamento] |
```

Em dividendos a segunda frase é: "A leitura da imagem termina antes de o resultado ser descartado."

## Tela D: confirmar Reiniciar ou Encerrar (US2.1, US2.2)

```
| Há um processamento em andamento                        |
| Reiniciar a aplicação vai interrompê-lo.                |
| Os resultados parciais serão descartados.               |
| [Continuar processando]        [Interromper e reiniciar] |
```

Para Encerrar, "Encerrar" e **Interromper e encerrar**.

## Tela E: interrompendo

```
| Status: Interrompendo                                   |
| Aguarde. Terminando o arquivo em leitura...             |
| [Processar notas (desat.)]  [Interrompendo... (desat.)] |
```

## Tela F: interrompido (US1.3)

```
| Status: Interrompido                                    |
| Processamento interrompido. Parciais descartados.       |
| Resultado anterior ao processamento interrompido        |
| (tabela, totais e link de download)                     |
```

- Sem resultado anterior: "Não há resultado anterior." e nenhuma tabela.
- Em dividendos, a tabela anterior da aba volta do mesmo modo.
- Filtros e arquivos continuam preenchidos.
- Depois de recarregar, a tabela anterior não volta (decisão de histórias, Q3); a planilha gravada continua para baixar.

## Mensagens de exceção

| Situação | Status | Mensagem |
|---|---|---|
| Falha ao interromper | Erro | "Não foi possível interromper. O processamento continua." |
| Falha ao reiniciar ou encerrar | Erro | "Não foi possível reiniciar (encerrar). Veja o log." |
| Terminou antes (planilha em gravação) | Concluído | "O processamento terminou antes de ser interrompido." |
| Imagem lida sem lançamentos | Concluído | "Nenhum lançamento encontrado na imagem." |
| Falha na leitura da imagem | Erro | "Não foi possível ler a imagem: <motivo>." |

## Recarregar a página (US3.2)

- Durante um processamento de notas ou de imagem: a página volta na aba correspondente, mostra o andamento e o botão de interromper (Q3).
- Ao terminar ou ser interrompido: mostra o resultado ou o aviso.

## Telas estreitas

Os botões se empilham na ordem: processar, interromper, demais ações.
