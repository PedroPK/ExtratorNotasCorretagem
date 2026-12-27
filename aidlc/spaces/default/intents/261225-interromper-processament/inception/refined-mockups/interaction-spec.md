# Especificação de interação

Fontes: [telas](mockups.md), [histórias](../user-stories/stories.md) (`stories`), [requisitos](../requirements-analysis/requirements.md) (`requirements`), [rascunhos](../../ideation/rough-mockups/wireframes.md) (`wireframes`), [fluxos](../../ideation/rough-mockups/user-flow.md) (`user-flow`) e [práticas](../practices-discovery/team-practices.md) (`team-practices`).

## Estados do processamento

```
ocioso -> processando -> concluido
                 |-> interrompendo -> interrompido
                 |                |-> concluido (terminou antes)
                 |-> falha
```

Texto: ocioso passa a processando; de processando vai para concluído, interrompendo ou falha; de interrompendo vai para interrompido ou concluído.

## Botão Interromper processamento

| Aspecto | Comportamento |
|---|---|
| Aparece | Somente com um processamento ativo, nas duas abas |
| Clique | Abre o diálogo; o processamento continua |
| Confirmar | Envia o pedido uma vez; o botão vira "Interrompendo..." e fica desativado, o que evita um segundo clique |
| Desistir | Fecha o diálogo, nada muda, o foco volta ao botão |
| Termina com o diálogo aberto | O diálogo se fecha e o resultado é mostrado |
| Falha do pedido | Mensagem de falha; o botão volta a ficar ativo; o erro é registrado no log |

## Reiniciar e Encerrar

| Situação | Comportamento |
|---|---|
| Sem processamento | Sem aviso; age direto, nas duas versões |
| Com processamento | Diálogo da Tela D; confirmado, mostra "Interrompendo" e só age depois da parada |
| Desistir | Nada muda |
| Termina com o diálogo aberto | O diálogo se fecha; é preciso clicar de novo, já sem confirmação |
| Falha ao interromper | A ação não prossegue; mensagem e log |
| Reinício concluído | A instância anterior saiu e a nova responde na mesma porta, com identificador de inicialização diferente; a página volta vazia |

## Servidor e página

- A página consulta o estado do processamento atual ao abrir e a cada 700 ms durante ele, o que serve à outra aba, a outras janelas e à página recarregada.
- O servidor é a fonte do estado: guarda o processamento atual, seu tipo (notas ou dividendos) e o resultado, inclusive o da imagem.
- Um segundo início é recusado enquanto houver um ativo. Depois de concluir, falhar ou interromper, um novo início é aceito.
- A leitura de dividendos passa a ser um processamento com identificador, como o de notas.
