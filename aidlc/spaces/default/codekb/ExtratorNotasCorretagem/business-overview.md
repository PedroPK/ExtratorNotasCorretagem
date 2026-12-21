# Visão de Negócio

## Domínio e propósito

O projeto automatiza a transcrição de operações de investimento a partir de notas de corretagem em PDF, com foco nos documentos da B3 e no fluxo pessoal descrito na documentação. A saída alimenta planilhas de controle de operações, preço médio, resultados e declaração fiscal. Há também um fluxo separado para extrair lançamentos de dividendos de imagens de extratos.

## Funcionalidades principais

- Ler PDFs isolados, PDFs em pastas ou PDFs contidos em ZIPs; suportar PDFs protegidos pela senha configurada.
- Extrair data do pregão, ticker, operação de compra/venda, quantidade e preço; normalizar e mapear descrições de ativos para tickers.
- Aplicar filtros opcionais por ano e ticker e ordenar arquivos por nome ou metadados.
- Resolver sobreposição de pregões entre arquivos: manter o grupo com mais operações; em empate, manter a primeira extração. Continuação de páginas do mesmo documento é preservada.
- Exportar resultados em CSV, XLSX e JSON; o fluxo principal também cria planilha com abas de dados e estrutura hierárquica.
- Oferecer interface web para upload/processamento, progresso, preview, download e cópia tabulada para Google Sheets.
- Ler imagens de extrato de dividendos por OCR e gerar colunas Data, Ticker, Tipo, Quantidade e Valor Recebido.
- Registrar métricas de execução e exibi-las em dashboard local.

## Atores e limites

O ator principal é a pessoa que fornece notas/ZIPs ou usa a pasta de entrada, revisa os dados extraídos e os transfere para sua planilha. O sistema automatiza a extração e apresentação; não substitui verificação financeira dos dados nem consulta diretamente a custódia da pessoa.

Não há persistência de domínio em banco de dados. Arquivos de entrada, resultados, logs, estatísticas e parciais da orquestração são manejados no filesystem local, segundo configuração.

## Contexto da iniciativa ativa

O trabalho atual pretende melhorar a tabela das operações extraídas e a transferência para Google Sheets. A implementação existente já oferece preview web, limite de 400 linhas visíveis e texto tabulado para todas as linhas; a oportunidade mais diretamente sustentada é aprimorar a legibilidade/interação da tabela sem quebrar a cópia integral existente.
