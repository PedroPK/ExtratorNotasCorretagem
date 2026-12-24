# Changelog

Todas as mudanças relevantes deste projeto serão documentadas neste arquivo.

## [1.8.0] - 2026-12-24

### Added
- Versão experimental em Rust, mantendo a implementação Python, com interface web, CLI, dashboard, extração de PDF/ZIP e exportação CSV, XLSX e JSON.
- Métricas identificam a implementação (`rust` ou `python`) para auxiliar na comparação das execuções.
- Testes para o progresso por worker e a cópia tabulada da tabela.

### Changed
- Quick Start prioriza a interface web Rust e documenta a execução Python como alternativa.
- Base de conhecimento atualizada com a estrutura e os componentes da versão Rust.

### Fixed
- O painel de processamento Rust recebe o progresso real e exibe as instâncias e os arquivos em processamento.
- A cópia das operações filtradas ou completas usa tabulações e quebras de linha reais, com escape de campos, para colagem no Google Sheets.

## [1.7.5] - 2026-12-18

### Added
- O rodapé da página mostra a data e a hora em que o processo do servidor foi iniciado. Depois de **Reiniciar aplicação**, esse horário muda e confirma que a instância nova está no ar.

## [1.7.4] - 2026-12-18

### Added
- Botão **Reiniciar aplicação** nas abas de dividendos e de notas. Ele sobe outra instância com o código atual do disco e a página recarrega quando a nova instância responde.
- Endpoint `POST /api/system/reboot`, protegido da mesma forma que o encerramento: só funciona quando o servidor foi iniciado pela linha de comando.
- Endpoint `GET /api/system/health`, com um identificador da instância em execução, para a página distinguir o processo antigo do novo.

### Changed
- O reinício fica bloqueado enquanto houver processamento em andamento.

## [1.7.3] - 2026-12-17

### Added
- Dashboard de estatísticas em `src/stats_webapp.py`, em `http://127.0.0.1:8011`, com o histórico de execuções lido de `resouces/output/stats`.
- Modo escuro na página de estatísticas. O botão **Modo escuro** / **Modo claro** guarda a escolha no navegador. Sem escolha anterior, a página segue o tema do sistema.
- Os blocos do dashboard ficam lado a lado conforme a largura da janela: título e texto, cartões de resumo, gráfico e destaques, e cada execução.

### Changed
- Cada execução no dashboard é um cartão, com os tempos e volumes em colunas que também se reorganizam. Em uma janela estreita, os blocos voltam a ficar um embaixo do outro.

## [1.7.2] - 2026-12-16

### Added
- A página web tem abas para o extrato de dividendos e para as notas de corretagem.
- A aba de notas processa a pasta de entrada ou PDFs/ZIPs enviados, com progresso, tempo decorrido, estimativa restante, preview, texto para o Google Sheets e download da planilha.
- A aba **Notas de corretagem** é a que abre primeiro. **Extrato de dividendos** fica em segundo.

## [1.7.1] - 2026-12-16

### Changed
- OCR de extrato por imagem passou de `ocrmac` (Vision, somente macOS) para `rapidocr` + `onnxruntime`, que roda no Windows, no macOS e no Linux só com o que o pip instala.

## [1.7.0] - 2026-12-15

### Added
- A mesma data de pregão vinda de arquivos diferentes entra uma vez só na planilha.
- Páginas seguintes do mesmo arquivo, com a mesma data, são tratadas como continuação da nota e permanecem juntas.
- Quando as versões divergem, fica o conjunto com mais operações. No empate, fica a primeira extração.
- O resumo da execução informa quantos registros foram descartados por data repetida (`records_discarded_overlap`).
- Testes em `TestSobreposicaoDeDatas` cobrem sobreposição entre arquivos, continuação de página, empate e compras idênticas.

## [1.5.1] - 2026-06-15

### Added
- Suporte ao cabeçalho de data "Hoje" nas imagens de extrato: quando detectado, os registros recebem a data atual do processamento automaticamente.

### Changed
- TSV gerado no processamento de imagem agora é ordenado pela coluna Data, da mais antiga para a mais recente.
- Resultados do OCR agora são reordenados por posição (bounding box) antes do parse: topo→base, esquerda→direita. Isso corrige a extração em layouts com duas colunas (descrição à esquerda, valor R$ à direita), onde o Vision framework retorna os elementos fora de ordem de leitura.

### Fixed
- Corrigido bug onde apenas 1 de N registros era extraído em imagens com coluna de valores R$ separada da coluna de descrições (layout comum em apps de corretoras).

## [1.5.0] - 2026-06-09

### Added
- Endpoint `POST /api/process-image` para processamento de extrato de dividendos por imagem.
- OCR no backend com `pytesseract` e `Pillow`.
- Geração de saída tabulada (`sheets_text`) pronta para copiar e colar no Google Sheets.
- Suporte no frontend para upload de imagem, drag and drop e colagem via Ctrl/Cmd+V.
- Botão de cópia para clipboard no formato de colunas: Data, Ticker, Tipo, Quantidade, Valor Recebido.
- Modo demo para E2E com `WEBAPP_E2E_DEMO=1`.

### Changed
- Fluxo da interface web ajustado de PDFs/ZIP para processamento de imagem de extrato de dividendos.
- Teste E2E atualizado para sincronização por estado determinístico da UI e captura de `webapp_sheets.png`.
- Documentação (`README.md` e `docs/QUICKSTART.md`) atualizada com forma de execução e pré-requisito de OCR (Tesseract).

### Fixed
- Correção de erro de JavaScript na página causada por escape inválido na montagem de texto tabulado, que impedia o submit no fluxo E2E.

## [1.4.1] - 2026-05-14

### Added
- Autoabertura de navegador ao subir o `webapp`.
- Endpoint e botão de encerramento da aplicação via interface.

## [1.4.0] - 2026-05-13

### Added
- Barra de progresso por arquivo na interface web e endpoints de job assíncrono.
