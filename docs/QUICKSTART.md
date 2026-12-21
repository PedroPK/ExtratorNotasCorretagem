# 🚀 Quick Start - Guia Rápido

Guia direto para instalar, configurar e executar a aplicação pela primeira vez.

## 1) Pré-requisitos

- Python 3.8+
- Git
- Terminal (macOS/Linux/Windows)

```bash
python3 --version
```

## 2) Instalação

```bash
# Clonar repositório
git clone <url-do-repositorio> ExtratorNotasCorretagem
cd ExtratorNotasCorretagem

# Criar ambiente virtual
python3 -m venv .venv

# Ativar ambiente (macOS/Linux)
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\activate

# Instalar dependências
ahh
```

## 3) Configuração mínima

Edite `resouces/application.properties`:

```properties
pdf.password=
logging.level=INFO
output.format=csv
input.folder=../resouces/inputNotasCorretagem
output.folder=../resouces/output
logs.folder=../resouces/output/logs
```

## 4) Entrada de arquivos

Coloque seus PDFs (ou ZIPs com PDFs) em:

`resouces/inputNotasCorretagem/`

## 5) Execução

### Processar tudo

```bash
python3 src/extratorNotasCorretagem.py
```

### Processar por ano

```bash
python3 src/extratorNotasCorretagem.py --year 2024
# ou
python3 src/extratorNotasCorretagem.py -y 2024
```

### Processar por ticker

```bash
python3 src/extratorNotasCorretagem.py --ticker PSSA3
# ou
python3 src/extratorNotasCorretagem.py -t PSSA3
```

### Processar por ano e ticker

```bash
python3 src/extratorNotasCorretagem.py --year 2024 --ticker PSSA3
```

### Controlar a ordem de processamento dos arquivos

```bash
# Padrão: ordem alfabética pelo nome
python3 src/extratorNotasCorretagem.py

# Por data de modificação
python3 src/extratorNotasCorretagem.py --sort-by mtime

# Por data de criação (atalho -s)
python3 src/extratorNotasCorretagem.py -s ctime
```

### Datas repetidas em arquivos diferentes

A mesma data de pregão que aparecer em mais de um PDF entra uma vez só. Páginas seguintes do mesmo arquivo, com essa data, são continuação da nota e permanecem. Se as versões tiverem quantidades diferentes, fica a que tem mais operações. No empate, fica a primeira extração. O log mostra quantos registros foram descartados.

### Ver ajuda da CLI

```bash
python3 src/extratorNotasCorretagem.py --help
```

## 6) Saídas

- Dados: `resouces/output/dados_extraidos_*.csv` (ou `xlsx/json`)
- Logs: `resouces/output/logs/extracao_*.log`

## 6.1) Testes automatizados

### Suite completa (unit + integração + cobertura)

```bash
bash scripts/run_tests.sh
```

Equivalente manual com cobertura:

```bash
pytest tests/ -v --cov=src --cov-report=term-missing --cov-report=html
```

O relatório HTML de cobertura é gerado em `htmlcov/index.html`.

### Apenas testes unitários e de integração (sem E2E)

```bash
pytest tests/ -v --ignore=tests/e2e
```

### Testes E2E com Playwright (interface web)

```bash
python3 tests/e2e/test_webapp_e2e.py
```

> O E2E sobe o servidor automaticamente na porta 8010, captura prints e os salva em `docs/img/`.

## 6.2) Frontend Web

Ao abrir, a aba ativa é **Notas de corretagem**. **Extrato de dividendos** é a segunda.

### Executar interface web

```bash
python3 src/webapp.py --orchestration
```

A URL `http://localhost:8000` é aberta automaticamente no navegador. Para desabilitar,
execute com `--no-open-browser`.

Para OCR local, a aplicação utiliza `rapidocr` com `onnxruntime`. Os dois são instalados por `pip install -r resouces/requirements.txt` e funcionam no Windows, no macOS e no Linux, sem biblioteca nativa do sistema. Na primeira leitura de imagem o modelo é baixado automaticamente.

### Aba Extrato de dividendos

| Campo ou botão | Para que serve |
| --- | --- |
| Área da imagem | Clique, arraste ou cole com Ctrl/Cmd+V. |
| **Data de recebimento** | Opcional. Só entra quando a imagem não tem data legível (`DD/MM/AAAA`). |
| **Processar imagem** | Executa o OCR. |
| **Limpar seleção** | Remove a imagem e o resultado. |
| **Copiar para Google Sheets** | Copia o texto tabulado. |
| **Ver preview** | Rola até a tabela. |
| **Reiniciar aplicação** | Sobe uma instância nova com o código atual e recarrega a página. |
| **Encerrar aplicação** | Desliga o servidor. |

Datas `DD/MM/AAAA` saem da imagem. **Hoje** vira a data do processamento. A cópia é ordenada da data mais antiga para a mais recente.

![Aba de dividendos](img/webapp_upload.png)

### Aba Notas de corretagem

| Campo ou botão | Para que serve |
| --- | --- |
| **Pasta de entrada** | Processa os PDFs já salvos em `resouces/inputNotasCorretagem/`, como a CLI. |
| **Enviar arquivos** | Processa um ou mais PDFs/ZIPs arrastados, sem alterar a pasta de entrada. |
| **Ano** | Opcional. Considera só arquivos com esse ano no nome. |
| **Ticker** | Opcional. Filtra um ativo, por exemplo `PSSA3`. |
| **Ordem dos arquivos** | Nome, data de modificação ou data de criação. |
| **Processar notas** | Inicia e mostra barra, tempo decorrido, estimativa, `processados / total` e a mensagem **Processando arquivo:**. |
| **Limpar** | Limpa o envio e o resultado da tela. |
| **Copiar linhas filtradas** | Copia as operações filtradas de todas as páginas, com cabeçalho e tabulação. |
| **Copiar todas as operações** | Copia todas as operações, independentemente dos filtros e da página exibida. |
| **Baixar planilha** | Download do arquivo gerado, com todos os registros. |
| **Reiniciar aplicação** | Sobe uma instância nova com o código atual e recarrega a página. |
| **Encerrar aplicação** | Desliga o servidor. |

A tabela permite filtrar cada coluna e escolher quantas linhas exibir por página. Os botões de cópia e download ficam junto ao resultado. Se a cópia falhar, verifique a permissão da área de transferência ou baixe a planilha.

![Aba de notas](img/webapp_notes.png)

![Notas enviadas](img/webapp_notes_upload.png)

![Progresso das notas](img/webapp_notes_progress.png)

![Resultado das notas](img/webapp_notes_preview.png)

### Detecção automática de datas

A aplicação detecta datas diretamente na imagem OCR (formato `DD/MM/YYYY`). O campo de data no formulário é usado apenas como fallback quando a imagem não contém data legível.

O cabeçalho **"Hoje"** é reconhecido automaticamente: quando presente na imagem, a data de processamento (`datetime.now()`) é usada como data dos registros daquela seção.

Os registros exportados para o Google Sheets são ordenados por data (do mais antigo ao mais recente), independentemente da ordem em que aparecem na imagem.

**Reiniciar aplicação** sobe uma instância nova com o código atual e recarrega a página. O rodapé mostra **Servidor iniciado em** com a data e a hora deste processo; o horário muda depois do reinício. Ao finalizar o uso, clique em **Encerrar aplicação** para desligar o servidor e liberar recursos computacionais.

### Gerar prints automaticamente (E2E)

```bash
# Se necessário, instale browsers do Playwright
python3 -m playwright install chromium firefox

# Execute o teste E2E de captura
python3 tests/e2e/test_webapp_e2e.py
```

O script salva os prints em `docs/img/`:

- `webapp_upload.png`, `webapp_upload_selected.png`, `webapp_progress.png`, `webapp_preview.png`, `webapp_sheets.png` (aba de dividendos)
- `webapp_notes.png`, `webapp_notes_upload.png`, `webapp_notes_progress.png`, `webapp_notes_preview.png`, `webapp_notes_sheets.png` (aba de notas)

## 6.3) Dashboard de estatísticas

```bash
python3 src/stats_webapp.py
```

Abre `http://127.0.0.1:8011`. Use `--no-open-browser` para não abrir o navegador.

A página lê `resouces/output/stats/execucao_*.json`. **Modo escuro** alterna o tema e guarda a escolha. Os cartões de resumo, o gráfico, os destaques e as execuções ficam lado a lado quando a janela é larga, e em uma coluna quando é estreita.

![Dashboard em modo claro](img/stats_dashboard_light.png)

![Dashboard em modo escuro](img/stats_dashboard_dark.png)

![Execuções recentes lado a lado](img/stats_dashboard_runs.png)

## 7) Troubleshooting rápido

### Erro de dependência (`ModuleNotFoundError`)

```bash
source .venv/bin/activate
pip install -r resouces/requirements.txt
```

### Pasta de entrada ausente

```bash
mkdir -p resouces/inputNotasCorretagem
```

### Nenhum registro extraído

- Verifique senha do PDF em `application.properties`
- Ajuste `logging.level=DEBUG` e revise os logs em `resouces/output/logs/`

### Encerramento via botão retorna exit code 143

- Comportamento esperado ao usar **Encerrar aplicação** na interface web.
- O servidor é finalizado com `SIGTERM` para liberar recursos de forma controlada.

## Leituras relacionadas

- Visão completa do projeto: [README.md](../README.md)
- Filtro de ano: [YEAR_FILTER.md](YEAR_FILTER.md)
- Plano de containers e fila: [ARQUITETURA_ORQUESTRACAO.md](ARQUITETURA_ORQUESTRACAO.md)
- Histórico de correções: [RELEASE_NOTES.md](RELEASE_NOTES.md)
