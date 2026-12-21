# Requisitos: tabela de operações

## Objetivo

Facilitar a consulta das operações extraídas de notas de corretagem e sua transferência para o Google Sheets. [desc]

## Requisitos funcionais

### FR1 — Apresentação da tabela

A interface deve apresentar as operações extraídas em uma tabela mais legível, com cabeçalhos identificando as colunas existentes. [desc] [Q1]

- Dado um resultado com operações, ao apresentá-lo, a tabela mostra os valores e os nomes das colunas correspondentes.
- Dado um resultado sem operações, a interface informa que não há registros, sem apresentar dados fictícios.

### FR2 — Filtros por coluna

Cada coluna deve oferecer um filtro no cabeçalho; filtros preenchidos simultaneamente devem restringir os resultados em conjunto. [Q1]

- Dadas operações com valores distintos, ao preencher um filtro, somente as linhas correspondentes permanecem no resultado filtrado.
- Ao limpar os filtros, todas as operações voltam ao resultado. Se nenhum registro corresponder, a interface informa o resultado vazio.

### FR3 — Paginação configurável

A tabela deve paginar o resultado filtrado e oferecer um campo para determinar quantos registros aparecem por página. [Q1]

- Dado um resultado maior que o tamanho da página, a pessoa consegue navegar entre páginas e consultar todas as linhas correspondentes.
- Ao alterar filtros ou tamanho da página, a página exibida deve continuar válida. Tamanhos inválidos não devem produzir uma paginação inválida.

### FR4 — Copiar operações filtradas

Um botão deve copiar todas as operações do resultado filtrado, incluindo as que não estão na página atual, em formato tabulado colável no Google Sheets. [desc] [Q2]

- Com um filtro ativo e resultados distribuídos em várias páginas, a cópia contém todas as linhas correspondentes, uma por linha, com colunas separadas por tabulação.
- Sem correspondências, a interface informa que não há operações filtradas para copiar.

### FR5 — Copiar todas as operações

Um segundo botão deve copiar todas as operações extraídas, inclusive as excluídas pelos filtros e as não exibidas na página atual, em formato tabulado colável no Google Sheets. [desc] [Q2]

- Com filtro ativo e múltiplas páginas, a cópia contém o conjunto integral das operações, uma por linha, com colunas separadas por tabulação.
- Sem operações, a interface informa que não há dados para copiar.

### FR6 — Retorno da cópia

A interface deve informar se a cópia foi concluída ou se o navegador recusou ou não disponibilizou o acesso à área de transferência. [desc]

## Requisitos não funcionais

### NFR1 — Integridade dos dados

Filtros, paginação e cópia não devem alterar valores ou ordem das operações extraídas; cada cópia deve preservar a ordem relativa e os valores do conjunto selecionado. [desc] [Q1] [Q2]

### NFR2 — Compatibilidade de transferência

Ao colar o texto copiado no Google Sheets, tabulações devem separar colunas e quebras de linha devem separar registros. A cópia mantém os cabeçalhos, como no comportamento existente. [desc]

## Restrições e contexto

- A alteração diz respeito ao resultado de notas de corretagem na interface existente; preservar os demais fluxos e exportações. [desc]
- A prévia existente limita a visualização a 400 linhas, enquanto a cópia atual inclui o conjunto integral com cabeçalho. A nova tabela não pode ocultar permanentemente registros devido a esse limite. [Q1] [Q2]
- Não está prevista integração autenticada com Google Sheets: a transferência solicitada ocorre por cópia e colagem. [desc]

## Premissas

- [assumption] A cópia filtrada inclui todas as páginas do resultado filtrado; sem filtros ativos, corresponde ao conjunto integral.
- [assumption] Os dois botões preservam o cabeçalho já incluído pela cópia existente.
- [assumption] O tamanho inicial da página e a regra de correspondência dos filtros podem seguir escolhas de implementação coerentes com a interface existente.

## Fora do escopo

- Alterar a extração financeira, os formatos de download ou o fluxo de dividendos. [desc]

## Questões em aberto

Nenhuma questão bloqueante identificada.

## Sources

- [desc] Initial description: `project-description.json` — solicitação de tabela melhor formatada e cópia para Google Sheets.
- [Q1] Resposta registrada em `requirements-analysis-questions.md`: filtros em cada cabeçalho, paginação e campo de quantidade por página.
- [Q2] Resposta registrada em `requirements-analysis-questions.md`: dois botões para copiar filtradas ou todas as operações.
