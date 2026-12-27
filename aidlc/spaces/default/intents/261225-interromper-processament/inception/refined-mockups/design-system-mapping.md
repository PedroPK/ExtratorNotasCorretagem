# Mapeamento para o visual existente

Fontes: [telas](mockups.md), [rascunhos](../../ideation/rough-mockups/wireframes.md) (`wireframes`), [fluxos](../../ideation/rough-mockups/user-flow.md) (`user-flow`), [histórias](../user-stories/stories.md) (`stories`), [requisitos](../requirements-analysis/requirements.md) (`requirements`) e [práticas](../practices-discovery/team-practices.md) (`team-practices`).

Não há biblioteca de componentes. A página usa CSS próprio, igual nas duas cópias.

## Componentes

| Elemento novo | Reaproveita |
|---|---|
| Botão Interromper | `button` com a classe `danger`, como o de Encerrar, em estilo próprio do formulário |
| Diálogos de confirmação | Novo `<dialog>` nativo, com o fundo `--panel-strong`, borda `--line` e raio `--radius` |
| Status Interrompendo e Interrompido | `status-pill` e `status-label`, com a cor `--warn` no interrompendo |
| Aviso da outra aba | Classe `message` existente |
| Rótulo "Resultado anterior" | Texto em `--muted` acima da tabela |

## Regras

- Reutilizar as variáveis de cor existentes; não criar cores novas.
- Mudar as duas cópias da página juntas.
- Os novos elementos recebem `data-testid` para os testes de ponta a ponta.
