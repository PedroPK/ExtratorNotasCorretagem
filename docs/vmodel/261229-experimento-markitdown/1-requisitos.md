---
nivel: 1
perfil: enxuto
status: aprovado
aprovacao: 2026-12-29, na conversa; perfil enxuto e limites mantidos, com a expectativa de tempo menor registrada
---
# Requisitos: experimento com o MarkItDown

## Contexto

O extrator lê as notas de corretagem em PDF com o pdfplumber e tem bastante código para reconhecer tabelas, descartar cabeçalhos e completar pelo texto as linhas que a tabela perdeu. A pergunta é se converter a nota para Markdown com o MarkItDown, e ler as operações desse Markdown, simplificaria o processamento sem perder operações.

O resultado é uma resposta com números: adotar ou não adotar. Concluir que não compensa também é sucesso.

**Onde vale:** só a versão Python. O MarkItDown é uma biblioteca Python.

**O que já se sabe, pela leitura do código do MarkItDown 0.1.10**

- Para PDF, ele usa por dentro o mesmo pdfplumber que o extrator já usa, com o pdfminer como alternativa. Uma leitura melhor não é garantida.
- Ele agrupa palavras pela posição na página, em vez de usar as linhas desenhadas da tabela. As colunas podem sair diferentes.
- Não foi encontrada opção para informar a senha do PDF.

**Definições**

- **Caminho atual:** o extrator como está no `main`.
- **Caminho MarkItDown:** nota convertida em Markdown pelo MarkItDown e operações lidas só desse Markdown.
- **Operação:** data, ticker, compra ou venda, quantidade e preço. Duas operações são iguais quando os cinco valores coincidem, com quantidade e preço comparados como números. Repetições contam.
- **Divergência:** operação que só um dos caminhos encontrou, ou que saiu com algum valor diferente.
- **Código de leitura:** linhas que transformam a nota em operações, sem comentários nem linhas vazias. O mapeamento de nomes para tickers serve aos dois caminhos e fica fora da conta.

**Fora do escopo:** trocar o extrator em uso, versão Rust, interface web, extratos em imagem (OCR), uso do MarkItDown por MCP e serviços pagos ou em nuvem. Se a resposta for "adotar", a troca será outro trabalho.

## Itens

### REQ-001 — Comparar os dois caminhos nas mesmas notas
- Origem: pedido
As mesmas notas passam pelos dois caminhos. O resultado mostra, no total e por nota: operações de cada caminho, operações iguais e divergências. Toda nota recebida aparece no resultado, inclusive a que falhar ou não tiver operações.

### REQ-002 — Permitir conferir cada divergência
- Origem: pedido
O caminho atual serve de referência, mas também pode errar. Cada divergência identifica a nota, a página quando conhecida e o valor de cada caminho, para a pessoa conferir no PDF e dizer qual está certo.

### REQ-003 — Aceitar as notas como elas são guardadas hoje
- Origem: pedido
O experimento lê uma pasta ou um ZIP e abre notas com senha usando a senha já configurada. Se o MarkItDown precisar de um passo extra para isso, esse passo entra na conta do código de leitura. Uma nota ilegível é registrada como falha e não interrompe as demais.

### REQ-004 — Medir a simplificação
- Origem: pedido
O resultado traz, para cada caminho: linhas de código de leitura, tempo total de leitura do mesmo lote e número de pacotes instalados e espaço em disco que o MarkItDown acrescenta.

### REQ-005 — Concluir por critérios definidos antes da medição
- Origem: pedido
A conclusão é "adotar" somente se todos os critérios forem atendidos:

1. Nenhuma operação correta do caminho atual se perde ou sai com valor errado no caminho MarkItDown.
2. O código de leitura diminui pelo menos 30%.
3. O tempo total de leitura é no máximo 1,5 vez o do caminho atual.

A pessoa espera que o caminho MarkItDown seja mais rápido que o atual. O resultado responde também a essa hipótese, sem que ela mude o critério 3.

Se algum falhar, a conclusão é "não adotar", com o critério e o número que a determinaram.

### REQ-006 — Manter as notas privadas
- Origem: pedido
O processamento é local e não envia conteúdo das notas pela rede. Resultados com dados das notas ficam só em pasta ignorada pelo git. O que for versionado traz apenas totais e exemplos fictícios, sem nome de arquivo, operação real ou senha.

### REQ-007 — Não alterar o extrator em uso
- Origem: pedido
O código em `src/` e as dependências do ambiente atual permanecem como estão. O MarkItDown fica em ambiente separado, e apagar o experimento não exige mudança no extrator.

## Testes de aceitação

### TA-001 — A pessoa vê a comparação do lote real
- Verifica: REQ-001, REQ-003
- Manual: executar o experimento no ZIP de notas da pasta de entrada e comparar a quantidade de notas do resultado com a do ZIP
Dado o ZIP com as notas reais, quando o experimento termina, então todas as notas aparecem no resultado, com as operações de cada caminho ou o motivo da falha.

### TA-002 — A pessoa confere as divergências no PDF
- Verifica: REQ-002
- Manual: abrir a lista de divergências, localizar cada uma no PDF indicado (até 20; acima disso, uma amostra de 20 que cubra todos os tipos) e anotar qual caminho está certo
Dada uma divergência listada, quando a pessoa abre a nota indicada, então encontra a operação e consegue decidir qual caminho acertou.

### TA-003 — A pessoa entende por que adotar ou não
- Verifica: REQ-004, REQ-005
- Manual: ler a conclusão e conferir os três critérios com os números apresentados
Dadas as medições e a conferência das divergências, quando a pessoa lê a conclusão, então vê o número de cada critério e a decisão que resulta deles.

### TA-004 — Nada pessoal vai para o repositório
- Verifica: REQ-006
- Manual: ler o diff completo da branch e procurar nomes de arquivos, operações reais e senha
Dado o experimento executado com notas reais, quando a pessoa revisa o diff, então encontra apenas código, totais e dados fictícios.

### TA-005 — O extrator continua igual
- Verifica: REQ-007
- Manual: conferir que o diff da branch não toca em src/ e processar uma nota pelo extrator, como de costume
Dado o experimento concluído, quando a pessoa usa o extrator, então ele funciona como antes, sem o MarkItDown instalado no ambiente dele.

## Dúvidas em aberto

Nenhuma. O perfil enxuto e os limites do REQ-005 foram mantidos. A massa é o ZIP atual, com 94 notas.
