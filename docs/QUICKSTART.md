# 🚀 Quick Start - Guia Rápido

Guia direto para instalar, configurar e executar a aplicação pela primeira vez.

## 1) Pré-requisitos para a versão Rust

- [Rust e Cargo](https://www.rust-lang.org/tools/install)
- No Windows, ferramentas de compilação C++ do Visual Studio
- Git
- Terminal (macOS/Linux/Windows)

```powershell
cargo --version
```

## 2) Instalação e interface web Rust

```powershell
git clone <url-do-repositorio> ExtratorNotasCorretagem
cd ExtratorNotasCorretagem
cd rust
cargo run --bin webapp -- --host 127.0.0.1 --port 18080
```

Abra `http://127.0.0.1:18080`. A primeira execução compila as dependências. A porta padrão do servidor Rust é 8000; 18080 é uma alternativa quando ela estiver ocupada ou reservada. Use `--no-open-browser` para não abrir o navegador automaticamente. Para encerrar, use `Ctrl+C` e volte à raiz com `cd ..`.

Na aba **Notas de corretagem**, escolha a pasta de entrada ou envie PDFs/ZIPs e clique em **Processar notas**. O cartão mostra o progresso, as instâncias e os arquivos em processamento. Após a conclusão, filtre a tabela e copie as linhas para o Google Sheets ou baixe a planilha.

> A versão Rust ainda está em validação. O OCR de dividendos depende do mecanismo do Windows; sem texto reconhecido, retorna uma lista vazia. A busca web do gerador de mapeamento Python não foi portada. O botão de reinício Rust ainda não reinicia o processo: pare-o e execute o comando novamente. O cancelamento de jobs também ainda não interrompe o processamento Rust.

### Alternativa: instalar a versão Python

Para usar Python, instale Python 3.8+ e execute, a partir da raiz:

```bash
# Criar ambiente virtual
python3 -m venv .venv

# Ativar ambiente (macOS/Linux)
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\activate

# Instalar dependências
pip install -r resouces/requirements.txt
```

## 3) Configuração mínima

Confira `resouces/application.properties` e ajuste as opções necessárias. Para a versão Rust, caminhos relativos são resolvidos a partir da raiz do projeto:

```properties
pdf.password=
logging.level=INFO
output.format=xlsx
input.folder=resouces/inputNotasCorretagem
output.folder=resouces/output
```

## 4) Entrada de arquivos

Coloque seus PDFs (ou ZIPs com PDFs) em:

`resouces/inputNotasCorretagem/`

## 5) Execução pela linha de comando

### Rust

Dentro de `rust/`:

```powershell
cargo run --bin extrator
cargo run --bin extrator -- --year 2024 --ticker PSSA3
cargo run --bin extrator -- --help
```

### Python: processar tudo

Os comandos Python abaixo são executados na raiz do projeto.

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

A mesma data de pregão que aparecer em mais de um PDF entra uma vez só. Páginas seguintes do mesmo arquivo, com essa data, são continuação da nota e permanecem. Se as versões tiverem quantidades diferentes, fica a que tem mais operações. No empate, fica a primeira extração.

### Ver ajuda da CLI

```bash
python3 src/extratorNotasCorretagem.py --help
```

## 6) Saídas

- Dados: `resouces/output/dados_extraidos_*.csv` (ou `xlsx/json`)
- Logs Python: conforme `logs.folder` em `resouces/application.properties`
- Estatísticas: `resouces/output/stats/execucao_*.json`, identificadas por implementação

## 6.1) Testes automatizados

### Rust

Dentro de `rust/`, execute `cargo test`. O teste de paridade pode ler um PDF de referência presente na pasta de entrada e gravar uma saída JSON. O teste de cópia também pode ser executado com Node.js: `node --test tests/notes_tsv.test.js`.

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

### Executar interface web Python

```bash
python3 src/webapp.py --orchestration
```

A URL `http://localhost:8010` é aberta automaticamente no navegador. Para desabilitar,
execute com `--no-open-browser`.

Na versão Python, o OCR local utiliza `rapidocr` com `onnxruntime`. Os dois são instalados por `pip install -r resouces/requirements.txt` e funcionam no Windows, no macOS e no Linux, sem biblioteca nativa do sistema. Na primeira leitura de imagem o modelo é baixado automaticamente.

### Aba Extrato de dividendos

| Campo ou botão | Para que serve |
| --- | --- |
| Área da imagem | Clique, arraste ou cole com Ctrl/Cmd+V. |
| **Data de recebimento** | Opcional. Só entra quando a imagem não tem data legível (`DD/MM/AAAA`). |
| **Processar imagem** | Executa o OCR. |
| **Limpar seleção** | Remove a imagem e o resultado. |
| **Copiar para Google Sheets** | Copia o texto tabulado. |
| **Ver preview** | Rola até a tabela. |
| **Reiniciar aplicação** | Na versão Python, sobe uma instância nova e recarrega a página. Na versão Rust, reinicie pelo terminal. |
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
| **Processar notas** | Inicia e mostra barra, tempo, `processados / total`, instâncias e arquivos em processamento. |
| **Limpar** | Limpa o envio e o resultado da tela. |
| **Copiar linhas filtradas** | Copia as operações filtradas de todas as páginas, com cabeçalho e tabulação. |
| **Copiar todas as operações** | Copia todas as operações, independentemente dos filtros e da página exibida. |
| **Baixar planilha** | Download do arquivo gerado, com todos os registros. |
| **Reiniciar aplicação** | Na versão Python, sobe uma instância nova e recarrega a página. Na versão Rust, reinicie pelo terminal. |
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

Na versão Python, **Reiniciar aplicação** sobe uma instância nova com o código atual e recarrega a página. O rodapé mostra **Servidor iniciado em** com a data e a hora deste processo. Ao finalizar o uso, clique em **Encerrar aplicação** ou interrompa o servidor no terminal.

### Gerar prints automaticamente (E2E)

```bash
# Se necessário, instale browsers do Playwright
python3 -m playwright install chromium firefox

# Execute o teste E2E de captura
python3 tests/e2e/test_webapp_e2e.py
```

O script salva os prints em `docs/img/`:

- `webapp_upload.png`, `webapp_upload_selected.png`, `webapp_progress.png`, `webapp_preview.png`, `webapp_sheets.png` (aba de dividendos)
- `webapp_notes.png`, `webapp_notes_upload.png`, `webapp_notes_progress.png`, `webapp_notes_preview.png` (aba de notas)

## 6.3) Dashboard de estatísticas

Versão Rust, dentro de `rust/`:

```powershell
cargo run --bin stats_webapp
```

Versão Python, a partir da raiz:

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
