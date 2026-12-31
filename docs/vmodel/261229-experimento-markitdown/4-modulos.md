---
nivel: 4
status: aprovado
aprovacao: 2026-12-29, na conversa; a pessoa salvou a senha e pediu para incluir as notas de 2026, sem objeções ao nível
---
# Módulos: experimento com o MarkItDown

## Organização

Tudo fica em `experimentos/markitdown/`, com os testes em `experimentos/markitdown/tests/`. O experimento roda em um ambiente próprio, `tmp/venv-markitdown`, com a mesma versão de Python e de pdfplumber do extrator. Os dois caminhos rodam nesse ambiente, para que a comparação de tempo seja justa. `src/` é importado sem alteração. Os resultados vão para `tmp/experimento-markitdown/`, que o git ignora.

## O que a amostra mostrou

Observado em notas reais, com letras e números mascarados:

- As linhas de negócio saem quase sempre como texto corrido. Algumas saem como linha de tabela, com colunas que mudam de uma para outra. Por isso a leitura ignora as barras `|` e trata toda linha como texto.
- Há dois começos de linha: `1-BOVESPA` e `B3 RV LISTADO`.
- O Markdown não marca a troca de página, mas cada página traz um cabeçalho `Nr. nota Folha Data pregão`, com a data em uma das linhas seguintes.
- As 4 notas com senha do lote também não abrem no extrator hoje, porque não há senha configurada.

## Decisão: um terceiro caminho, de controle

O leitor de linhas também é aplicado ao texto que o pdfplumber já entrega, sem MarkItDown. Sem esse controle, um código menor poderia ser atribuído ao MarkItDown quando o mérito fosse só do leitor novo. O controle é informativo e não entra nos critérios do REQ-005.

## Itens

### MOD-001 — `leitura.py`: `converter(conteudo, senha=None) -> str`
- Origem: REQ-003, REQ-006
Recebe os bytes do PDF e devolve o Markdown do MarkItDown, com plugins desligados e sem uso de rede. Se o PDF tiver senha, remove a proteção em memória com o pypdfium2, que já é dependência do pdfplumber, e nunca grava a cópia aberta em disco.

- Senha ausente ou errada: `NotaIlegivel` com o motivo "senha ausente ou incorreta", sem mostrar a senha.
- Conteúdo que não é PDF: `NotaIlegivel` com o motivo "PDF inválido".

### MOD-002 — `leitura.py`: `ler_operacoes(texto, mapeamento) -> list[dict]`
- Origem: REQ-001, REQ-002
Lê Markdown ou texto puro e devolve operações com `Data`, `Ticker`, `Operação`, `Quantidade`, `Preço` e `_pagina`.

1. Troca `|` por espaço e junta espaços repetidos em cada linha.
2. O cabeçalho `Data pregão` inicia uma página. A primeira data `DD/MM/AAAA` depois dele vale até o próximo cabeçalho. Página é a ordem do cabeçalho no arquivo.
3. Operação é a linha com `1-BOVESPA` ou `B3 RV LISTADO`, C ou V, mercado, especificação, quantidade, preço, valor e D ou C no fim. O prazo e a coluna de observação (como `#`) são opcionais.
4. Quantidade aceita milhar com ponto (`1.000` vale 1000). Números usam `_normalize_number` do extrator, depois de retirado o ponto de milhar da quantidade.
5. O ticker sai de `_extract_ticker_from_cells`, do extrator, com o mesmo mapeamento.

Duas operações na mesma linha são lidas separadamente. Operações idênticas são mantidas. Linha sem ticker reconhecido ou antes de qualquer data é descartada. Texto vazio devolve lista vazia.

### MOD-003 — `comparacao.py`: `comparar(atual, candidato) -> dict`
- Origem: REQ-001, REQ-002
Compara duas listas de operações de uma nota e devolve `iguais` (quantidade) e `divergencias` (lista).

- A chave é data, ticker, operação, quantidade e preço, com números em `Decimal`: `10`, `10.0` e `10.00` são iguais. Número inválido é comparado como texto.
- Repetições contam: duas no atual e uma no candidato dão uma igual e uma divergência.
- Do que sobrar, operações com a mesma data e ticker formam um par `valor diferente`, na ordem em que aparecem. As demais são `só no atual` ou `só no candidato`.
- Cada divergência traz o tipo, a página de cada lado quando conhecida e os valores dos dois lados.

### MOD-004 — `medicao.py`: `contar_linhas(...)` e `custo_dependencias(...)`
- Origem: REQ-004
`contar_linhas(caminho, funcoes=None, trecho=None) -> int` conta linhas com código. Ignora linhas vazias, comentários e docstrings. Função ou marca inexistente é erro, para a conta não sair menor sem aviso.

- Caminho atual: `_normalize_number`, `_extract_operations_from_text`, `_is_likely_header`, `_is_valid_data_row` e, em `processar_pdf`, a abertura com senha e o trecho que vai da extração da data até o fim do complemento por texto. Métricas, logs de arquivo e mapeamento de ticker ficam fora.
- Caminho MarkItDown: `leitura.py` inteiro e `_normalize_number`.
- Controle: `ler_operacoes`, com as constantes que usa, `_normalize_number` e a abertura com senha do extrator.

`custo_dependencias(base, com_markitdown) -> dict` recebe as listas de pacotes, com o tamanho em bytes de cada um, e devolve quantos pacotes e quantos MB o MarkItDown acrescenta.

### MOD-005 — `conclusao.py`: `concluir(medidas, conferencia) -> dict`
- Origem: REQ-005
Aplica os três critérios e devolve a decisão, o número de cada critério e se o caminho MarkItDown foi mais rápido.

- Critério 1: divergência que a pessoa marcou como `atual` reprova. As marcadas como `candidato` ou `nenhum` não reprovam. Divergência `só no candidato` marcada como `atual` significa operação inventada e também reprova.
- Critério 2: redução de pelo menos 30%, inclusive.
- Critério 3: razão de tempo até 1,5, inclusive.
- Qualquer critério reprovado dá `não adotar`, mesmo que falte conferir divergências. Sem reprovação e com divergência por conferir, dá `pendente`. Só com tudo aprovado dá `adotar`.
- Sem operações no caminho atual, tempo zero ou contagem zero: erro, porque não há o que comparar.

### MOD-006 — `executar.py`: `processar_nota(...)` e linha de comando
- Origem: REQ-001, REQ-002, REQ-003, REQ-004, REQ-006
`python experimentos/markitdown/executar.py <pasta ou zip> [--mapeamento arquivo] [--processos 4]`. A senha vem da variável de ambiente `EXPERIMENTO_PDF_SENHA` ou, na falta dela, da configuração do extrator. Nunca vem da linha de comando. A variável existe porque `application.properties` é versionado, e uma senha escrita ali poderia ir para um commit.

`processar_nota` passa uma nota pelos três caminhos e devolve operações, tempo e falha de cada um. A ordem dos caminhos se alterna entre as notas, para nenhum ganhar sempre com o arquivo já em memória. O tempo do lote é a soma dos tempos por nota.

- Nota que falha em todos os caminhos aparece como falha e fica fora dos critérios.
- Nota que falha só no candidato: cada operação do atual vira divergência `só no atual`.
- Falha em uma nota não interrompe as outras.
- Entrada inexistente ou sem PDF: mensagem clara e saída 2.

Grava em `tmp/experimento-markitdown/`:

| Arquivo | Conteúdo |
| --- | --- |
| `notas.csv` | Uma linha por nota: operações de cada caminho, iguais, divergências, tempos e falha |
| `divergencias.csv` | Uma linha por divergência, com a coluna `correto` vazia, para a pessoa preencher com `atual`, `candidato` ou `nenhum` |
| `resumo.md` | Só totais, critérios e decisão, sem nome de arquivo nem operação. É o único que pode ser copiado para o git |

Se `divergencias.csv` já tiver respostas, uma nova execução as mantém para as divergências que continuam iguais.

### MOD-007 — `requirements.txt` e `README.md` do experimento
- Origem: REQ-006, REQ-007
`requirements.txt` fixa as versões do ambiente separado: `markitdown[pdf]`, a versão de pdfplumber do extrator, pandas e, só para os testes, pytest e reportlab. O `README.md` explica como criar o ambiente, executar, conferir as divergências e apagar tudo.

## Testes de unidade

Os PDFs dos testes são gerados na hora, com dados fictícios.

### TU-001 — converte nota aberta e nota com senha
- Verifica: MOD-001
- Teste: experimentos/markitdown/tests/test_leitura.py::test_converte_nota_aberta
- Teste: experimentos/markitdown/tests/test_leitura.py::test_converte_nota_com_senha

### TU-002 — senha errada e arquivo inválido viram NotaIlegivel, sem expor a senha
- Verifica: MOD-001
- Teste: experimentos/markitdown/tests/test_leitura.py::test_senha_ausente_ou_errada
- Teste: experimentos/markitdown/tests/test_leitura.py::test_conteudo_que_nao_e_pdf

### TU-003 — conversão funciona com a rede bloqueada
- Verifica: MOD-001
- Teste: experimentos/markitdown/tests/test_leitura.py::test_converte_sem_rede

### TU-004 — lê os dois começos de linha, em texto corrido e em tabela
- Verifica: MOD-002
- Teste: experimentos/markitdown/tests/test_leitura.py::test_le_linhas_de_negocio

### TU-005 — data e página acompanham o cabeçalho
- Verifica: MOD-002
- Teste: experimentos/markitdown/tests/test_leitura.py::test_data_e_pagina

### TU-006 — quantidade com milhar, repetidas, duas na mesma linha e observação
- Verifica: MOD-002
- Teste: experimentos/markitdown/tests/test_leitura.py::test_quantidade_com_milhar
- Teste: experimentos/markitdown/tests/test_leitura.py::test_mantem_repetidas_e_duas_na_linha
- Teste: experimentos/markitdown/tests/test_leitura.py::test_prazo_e_observacao_opcionais

### TU-007 — texto vazio, resumo da nota e ticker desconhecido não geram operação
- Verifica: MOD-002
- Teste: experimentos/markitdown/tests/test_leitura.py::test_descarta_o_que_nao_e_operacao

### TU-008 — formatos numéricos equivalentes são iguais e repetições contam
- Verifica: MOD-003
- Teste: experimentos/markitdown/tests/test_comparacao.py::test_iguais_e_repeticoes

### TU-009 — classifica os três tipos de divergência
- Verifica: MOD-003
- Teste: experimentos/markitdown/tests/test_comparacao.py::test_tipos_de_divergencia

### TU-010 — conta só linhas com código e recusa função inexistente
- Verifica: MOD-004
- Teste: experimentos/markitdown/tests/test_medicao.py::test_conta_so_codigo
- Teste: experimentos/markitdown/tests/test_medicao.py::test_funcao_ou_marca_inexistente

### TU-011 — soma só os pacotes acrescentados
- Verifica: MOD-004
- Teste: experimentos/markitdown/tests/test_medicao.py::test_custo_das_dependencias

### TU-012 — cada critério reprova sozinho e os limites são inclusivos
- Verifica: MOD-005
- Teste: experimentos/markitdown/tests/test_conclusao.py::test_criterios_e_limites

### TU-013 — divergência por conferir deixa pendente, e falta de dados é erro
- Verifica: MOD-005
- Teste: experimentos/markitdown/tests/test_conclusao.py::test_pendente_e_sem_dados

### TU-014 — lote com nota boa, inválida e protegida é processado até o fim
- Verifica: MOD-006
- Teste: experimentos/markitdown/tests/test_executar.py::test_lote_com_falhas
- Teste: experimentos/markitdown/tests/test_executar.py::test_pasta_e_zip
- Teste: experimentos/markitdown/tests/test_executar.py::test_origem_da_senha

### TU-015 — entrada sem PDF sai com 2, e respostas já dadas são mantidas
- Verifica: MOD-006
- Teste: experimentos/markitdown/tests/test_executar.py::test_entrada_sem_pdf
- Teste: experimentos/markitdown/tests/test_executar.py::test_mantem_respostas

### TU-016 — resumo não contém nome de arquivo, operação nem senha
- Verifica: MOD-006
- Teste: experimentos/markitdown/tests/test_executar.py::test_resumo_sem_dados_pessoais

### TU-017 — o experimento não aparece no extrator e usa o mesmo pdfplumber
- Verifica: MOD-007
- Teste: experimentos/markitdown/tests/test_isolamento.py::test_src_nao_cita_o_experimento
- Teste: experimentos/markitdown/tests/test_isolamento.py::test_mesma_versao_do_pdfplumber
