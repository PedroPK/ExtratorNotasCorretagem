# Lista de acessibilidade (WCAG 2.1 AA)

Fontes: [telas](mockups.md), [especificação](interaction-spec.md), [rascunhos](../../ideation/rough-mockups/wireframes.md) (`wireframes`), [fluxos](../../ideation/rough-mockups/user-flow.md) (`user-flow`), [histórias](../user-stories/stories.md) (`stories`), [requisitos](../requirements-analysis/requirements.md) (`requirements`) e [práticas](../practices-discovery/team-practices.md) (`team-practices`).

## Itens a verificar

- [ ] Todos os botões novos funcionam com Tab, Enter e Espaço; a ordem é processar, interromper, demais.
- [ ] Os três diálogos (interromper, reiniciar, encerrar) começam com o foco em **Continuar processando**, prendem o foco, fecham com Esc e devolvem o foco ao botão de origem.
- [ ] Os diálogos têm título associado (`aria-labelledby`).
- [ ] A chegada do botão, "Interrompendo", "Interrompido", "Concluído" e os avisos são anunciados por uma região `role="status"`; falhas usam `role="alert"`.
- [ ] Nenhum estado depende só de cor: todos têm texto.
- [ ] Contraste de texto de pelo menos 4,5:1 nos novos elementos, inclusive o botão desativado.
- [ ] Após interromper, o foco vai para o botão de processar.
- [ ] Verificado também com zoom de 200% e tela estreita.
