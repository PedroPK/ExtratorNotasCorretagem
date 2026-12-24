# Visão de negócio

## Propósito

O **Extrator Notas Corretagem** lê notas de negociação da corretora Clear (PDFs da B3) e produz uma planilha de operações para controle pessoal: preço médio, lucro/prejuízo, Imposto de Renda e conferência de custódia. O autor relata divergências em aplicativos que consomem APIs da B3 e mantém o controle em planilha alimentada por esta extração (`README.md`).

Há um segundo fluxo: ler a imagem de um extrato de dividendos por OCR e montar colunas para colar no Google Sheets.

## Atores

- Investidor pessoa física que opera na B3 e guarda PDFs/ZIPs das notas.
- A mesma pessoa, pela interface web local ou pela linha de comando.
- Operador que gera, sanitiza e revisa o mapeamento descrição → ticker.

## Funcionalidades principais

1. Processar pasta, ZIP ou PDFs individuais de notas, inclusive PDFs protegidos por senha.
2. Filtrar por ano no nome do arquivo e por ticker após a extração.
3. Ordenar arquivos por nome, data de modificação ou data de criação.
4. Resolver o ticker a partir do nome do ativo (regex B3, mapeamento em arquivo, dicionário interno, fuzzy).
5. Deduplicar a mesma data de pregão vinda de arquivos diferentes; preservar continuação de página no mesmo arquivo.
6. Exportar CSV, XLSX (abas Dados e Árvore) ou JSON.
7. Processar em laço sequencial ou em workers locais, conforme feature flag.
8. Interface web com abas Notas de corretagem e Extrato de dividendos, progresso, preview, cópia tabulada e download.
9. Dashboard de histórico de execuções (tempo, médias, modo sequencial ou orquestrado).
10. Utilitários de coleta de descrições, geração, sanitização e revisão de mapeamentos.

## Regras de negócio observadas no código

- Colunas exportadas: `Data`, `Ticker`, `Operação`, `Quantidade`, `Preço`.
- Operação: `C` (compra) ou `V` (venda).
- Números brasileiros (`1.234,56`) viram ponto decimal na extração; no XLSX o preço volta a usar vírgula.
- Filtro de ano exige o ano no nome do arquivo; arquivo sem ano é ignorado quando o filtro está ativo.
- Entre arquivos, a data repetida fica com o conjunto que tiver mais operações; no empate, fica a primeira extração. As duas versões não são somadas.
- Páginas seguintes do mesmo arquivo, mesma data e sem outro pregão no meio, são continuação da nota.
- Tickers de opção e sufixo `F` de fracionário são tratados pelos utilitários de mapeamento (itens DONE em `docs/ToDos.txt`).

## Fora do comportamento atual

- Cálculo de preço médio, gráficos de alocação e estatísticas de volume (`docs/ToDos.txt` itens 4, 5 e 15).
- Containers, Redis e Kubernetes (`docs/ARQUITETURA_ORQUESTRACAO.md` descreve o plano; a execução atual usa threads no processo).
- Reescrita em Rust (`docs/ToDos.txt` item 24).

## Dados sensíveis

PDFs, ZIPs, planilhas e JSON de saída estão no `.gitignore`. A senha de PDF vive em `resouces/application.properties`.
