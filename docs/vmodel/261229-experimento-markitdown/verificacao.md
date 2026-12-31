# Verificação: experimento com o MarkItDown

Suíte antes da mudança: `pytest --ignore=tests/e2e`, 474 passed
Suíte depois da mudança: `pytest --ignore=tests/e2e`, 474 passed; testes do experimento, 52 passed

Os testes de navegador (`tests/e2e`) não foram executados: `src/` não mudou.

| Teste | Resultado | Evidência |
| --- | --- | --- |
| TU-001 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-002 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-003 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-004 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-005 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-006 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-007 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-008 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-009 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-010 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-011 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-012 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-013 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-014 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-015 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-016 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TU-017 | PASSOU | pytest no ambiente do experimento, 2026-12-29, 52 passed no total |
| TA-001 | PENDENTE | aguarda a pessoa |
| TA-002 | PENDENTE | aguarda a pessoa |
| TA-003 | PENDENTE | aguarda a pessoa |
| TA-004 | PENDENTE | aguarda a pessoa |
| TA-005 | PENDENTE | aguarda a pessoa |

## Medição no lote real

94 notas, todas comparadas, sem falhas. A primeira execução deixou 4 notas protegidas de fora, porque a senha configurada naquele momento não as abria. Esta é a segunda, com a senha correta passada por variável de ambiente.

| Caminho | Operações | Iguais ao atual | Divergências | Tempo | Linhas de código |
| --- | --- | --- | --- | --- | --- |
| atual | 7905 | 7905 | 0 | 1594,0 s | 306 |
| candidato (MarkItDown) | 7960 | 7697 | 470 | 1055,0 s | 69 |
| controle (sem MarkItDown) | 8148 | 7884 | 284 | 1069,1 s | 55 |

O tempo é a soma dos tempos por nota, com 4 processos. Razão do candidato para o atual: 0,66. O MarkItDown acrescenta 6 pacotes e 30,2 MB.

## Causa das divergências do candidato

Análise feita por amostra nas linhas originais dos PDFs, com valores mascarados, sobre as 90 notas da primeira execução. A segunda acrescentou só uma divergência, `só no candidato`, cuja causa não foi examinada. As causas ainda precisam da conferência da pessoa (TA-002).

| Quantidade | Tipo | Causa observada | Quem parece certo |
| --- | --- | --- | --- |
| 262 | só no candidato | O atual não lê linhas que a tabela do pdfplumber não captura. São sobretudo linhas `B3 RV LISTADO`, que a leitura complementar por texto não reconhece | candidato |
| 187 | só no atual | Uma nota com outro layout: o MarkItDown põe o nome do ativo na linha de baixo, fora da linha da operação. O controle lê essas operações | atual |
| 13 | só no atual | Linhas com outro começo, fora da regra 3 do MOD-002 | atual |
| 7 | só no atual | O atual grava a mesma linha duas vezes, com dois tickers | candidato |
| 1 | valor diferente | O atual lê o ponto de milhar da quantidade como decimal | candidato |

Uma contagem de linhas de negócio por um terceiro motor (pdfium) achou 8290 nas 90 notas sem senha. Nenhum caminho chega a esse número: faltam 320 ao controle. Parte são ativos sem ticker no mapeamento, que os três caminhos descartam sem aviso.

## Falhas e retornos de nível

- Testes de `test_executar.py` falharam na primeira execução por erro da massa fictícia, corrigida sem afrouxar as verificações: o ativo usava código em vez do nome; uma linha `B3 RV LISTADO` não podia ser lida pelo caminho atual sem tabela desenhada; faltavam os quadros que fazem o MarkItDown tratar a página como formulário.
- A regra 3 do MOD-002 está incompleta: só prevê dois começos de linha, e o lote tem outros (13 operações). Não foi corrigida, porque não muda a conclusão: as 187 operações do outro layout já afetam só o MarkItDown.

## Revisão independente

Agente `v-model-verificador`, 2026-12-29: **reprovado**, com 8 achados. A direção da resposta não mudou. Ele não conferiu as causas das divergências nem a contagem pelo pdfium.

| Achado | Tratamento |
| --- | --- |
| Item corrompido no ZIP interrompia o lote | Corrigido em `executar.py`, com teste |
| 4 notas protegidas fora da medição | Lote reexecutado com as 94 notas |
| Medições da decisão sem teste integrado | Testes acrescentados |
| Ordem, paralelismo, mapeamento, página e falhas sem teste efetivo | Testes acrescentados |
| Chave de comparação pouco testada | Testes acrescentados |
| Plugins e cópia sem senha em disco sem teste | Testes acrescentados |
| Custo contava um pacote que o extrator já tem | Corrigido: a base passa a ser o `.venv` do extrator |
| Versões não fixadas | Corrigido em `requirements.txt`; saíram dois pacotes desnecessários |

Depois das correções, 13 alterações propositais no código, uma por vez, foram todas detectadas pelos testes. O revisor não reavaliou a versão corrigida.

Ficam na especificação dois pontos a acertar, se o trabalho continuar: a regra 3 do MOD-002, citada acima, e o erro de página do extrator, que o código trata como falha da nota e o MOD-006 não descreve.
