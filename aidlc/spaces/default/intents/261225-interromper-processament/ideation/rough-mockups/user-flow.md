# Fluxos de uso: interromper o processamento

Fontes: [rascunhos de tela](wireframes.md), [intenção aprovada](../intent-capture/intent-statement.md) (`intent-statement`), [escopo](../scope-definition/scope-document.md) (`scope-document`) e [lista priorizada](../scope-definition/intent-backlog.md) (`intent-backlog`).

Os fluxos são os mesmos nas versões Python e Rust. A pessoa é sempre quem processa notas de corretagem ou extratos de dividendos.

## Visão geral

```
[Sem processamento] --processar--> [Processando] --termina--> [Concluido]
                                        |
                     interromper, reiniciar ou encerrar
                                        |
                                        v
                                 [Confirmacao]
                                   |        |
                     continuar     |        |  confirmar
              (volta a Processando)|        |
                                            v
                                    [Interrompendo]
                                     |           |
                              parou  |           |  falhou
                                     v           v
                              [Interrompido]  [Erro: continua processando]
                                     |
                   +-----------------+------------------+
                   |                 |                  |
              interromper        reiniciar           encerrar
                   |                 |                  |
                   v                 v                  v
            [Pode comecar     [Aplicacao volta   [Aplicacao
             outro]            pronta]            encerrada]
```

## Fluxo 1: interromper e recomeçar

**Início:** a pessoa percebe que quer parar o processamento em andamento.

1. Clica em **Interromper processamento**. A tela pede confirmação.
2. Confirma. O status passa a **Interrompendo**.
3. A atividade para. O status passa a **Interrompido** e a tabela do resultado anterior volta, se houver.
4. Ajusta os filtros ou arquivos, se quiser, e clica em **Processar**.

**Resultado:** um novo processamento começa sem esperar a conclusão normal do anterior.

## Fluxo 2: reiniciar durante um processamento

1. Clica em **Reiniciar aplicação**. A tela avisa que há um processamento em andamento e pede confirmação.
2. Confirma em **Interromper e reiniciar**. O status passa a **Interrompendo**.
3. A atividade para e a aplicação reinicia.

**Resultado:** a aplicação volta pronta para uso, sem processamento em andamento. Na versão Rust, este resultado depende da decisão em aberto no escopo sobre completar o reinício.

## Fluxo 3: encerrar durante um processamento

1. Clica em **Encerrar aplicação**. A tela avisa que há um processamento em andamento e pede confirmação.
2. Confirma em **Interromper e encerrar**. O status passa a **Interrompendo**.
3. A atividade para e a aplicação é encerrada.

**Resultado:** a aplicação encerra sem deixar atividade de processamento para trás.

## Caminhos alternativos

| Situação | O que acontece |
|---|---|
| A pessoa desiste na confirmação | O processamento segue sem alteração. |
| O processamento termina com a confirmação aberta | A pergunta se fecha e o resultado completo é mostrado. Se a ação era reiniciar ou encerrar, a pessoa clica de novo, já sem confirmação. |
| A interrupção falha | A tela informa que o processamento continua e permite tentar de novo. |
| Não havia resultado anterior | A tela mostra só o aviso de interrupção. |
| Reiniciar ou encerrar sem processamento em andamento | Funciona como hoje, sem a nova confirmação. |

## Relação com o escopo

| Fluxo | Capacidades | Itens da lista priorizada |
|---|---|---|
| 1 | S1, S2, S5 | 1 (Python) e 3 (Rust) |
| 2 | S3, S5 | 2 (Python) e 4 (Rust) |
| 3 | S4, S5 | 2 (Python) e 4 (Rust) |
