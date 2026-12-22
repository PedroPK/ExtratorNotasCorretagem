# Visão de Negócio

## Domínio e propósito

O ExtratorNotasCorretagem automatiza a leitura de notas de corretagem brasileiras e cria registros estruturados de operações de investimento. O propósito é reduzir a manutenção manual de planilhas pessoais usadas para preço médio, lucros/prejuízos e declaração de imposto de renda. O sistema também lê extratos de dividendos/rendimentos a partir de imagens e produz uma tabela.

## Funcionalidades principais

- Entrada por PDF individual, pasta, arquivo ZIP ou upload HTTP.
- Extração por tabelas de `pdfplumber`, com fallback por texto.
- Reconciliação de datas repetidas entre PDFs e preservação da continuidade entre páginas da mesma nota.
- Filtro por ano e ticker; ordenação por nome, data de modificação ou criação.
- Exportação em CSV, XLSX/Excel e JSON.
- Interface FastAPI com preview, conjunto completo, filtros por coluna, paginação, cópia TSV e download.
- OCR de imagens de dividendos/rendimentos para Data, Ticker, Tipo, Quantidade e Valor Recebido.
- Estatísticas históricas por execução e dashboard local.
- Processamento paralelo opcional com threads locais, parciais JSON e reducer.

## Usuários e limites

A pessoa usuária fornece documentos e revisa os registros. O operador da CLI escolhe filtros e modo de execução; o operador local inicia os servidores. Não há banco de domínio, sistema financeiro, autenticação ou validação fiscal. Precisão depende do layout da corretora e das heurísticas de tabelas/texto.

## Fluxos de dados

1. PDFs ou ZIPs são descobertos ou enviados.
2. `processar_pdf` produz Data/Ticker/Operação/Quantidade/Preço com metadados internos.
3. Operações são filtradas, ordenadas e reconciliadas.
4. Um DataFrame é exportado e o resultado integral alimenta a interface.
5. Imagens seguem fluxo OCR separado.
6. Execuções gravam JSON em `resouces/output/stats`; o dashboard agrega esse histórico.
