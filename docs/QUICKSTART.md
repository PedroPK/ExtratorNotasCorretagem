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
cargo run --release --bin webapp -- --host 127.0.0.1 --port 18080
```

`--release` deixa a leitura de imagem bem mais rápida: cerca de 4 s por imagem, contra cerca de 14 s sem ele (medido em um Mac Intel). A primeira compilação demora mais.

**Mac e Linux, antes de ler imagens de dividendos:** rode uma vez, na raiz do projeto, o comando abaixo. Ele baixa e confere os modelos (cerca de 31 MB) e o ONNX Runtime em `rust/ocr-assets/`; repetir não baixa o que já está certo. No Windows não é necessário.

```bash
cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr
```

Abra `http://127.0.0.1:18080`. A primeira execução compila as dependências. A porta padrão do servidor Rust é 8000; 18080 é uma alternativa quando ela estiver ocupada ou reservada. Use `--no-open-browser` para não abrir o navegador automaticamente. Para encerrar, use `Ctrl+C` e volte à raiz com `cd ..`.

Na aba **Notas de corretagem**, escolha a pasta de entrada ou envie PDFs/ZIPs e clique em **Processar notas**. O cartão mostra o progresso, as instâncias e os arquivos em processamento. Após a conclusão, filtre a tabela e copie as linhas para o Google Sheets ou baixe a planilha.

> A versão Rust ainda está em validação. O OCR de dividendos usa o mecanismo do Windows ou, no Mac e no Linux, os modelos do RapidOCR; quando não dá para ler a imagem, a tela informa o motivo. Cada envio pela página aceita até 50 MB (limite só da versão Rust). A busca web do gerador de mapeamento Python não foi portada. Para aplicar mudanças no código, pare o servidor e execute o `cargo run` novamente.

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

Se os PDFs tiverem senha, preencha `pdf.password` só no seu computador. O arquivo é versionado com o campo vazio: não faça commit dele com a senha, nem escreva a senha no código.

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
| **Interromper processamento** | Só aparece durante um processamento. Pede confirmação e descarta o que estava sendo processado. |
| **Reiniciar aplicação** | Sobe uma instância nova e recarrega a página. Com processamento em andamento, pede confirmação e interrompe antes. |
| **Encerrar aplicação** | Desliga o servidor. Com processamento em andamento, pede confirmação e interrompe antes. |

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
| **Interromper processamento** | Só aparece durante um processamento. Pede confirmação e descarta o que estava sendo processado. |
| **Reiniciar aplicação** | Sobe uma instância nova e recarrega a página. Com processamento em andamento, pede confirmação e interrompe antes. |
| **Encerrar aplicação** | Desliga o servidor. Com processamento em andamento, pede confirmação e interrompe antes. |

A tabela permite filtrar cada coluna e escolher quantas linhas exibir por página. Os botões de cópia e download ficam junto ao resultado. Se a cópia falhar, verifique a permissão da área de transferência ou baixe a planilha.

![Aba de notas](img/webapp_notes.png)

![Notas enviadas](img/webapp_notes_upload.png)

![Progresso das notas](img/webapp_notes_progress.png)

![Resultado das notas](img/webapp_notes_preview.png)

### Detecção automática de datas

A aplicação detecta datas diretamente na imagem OCR (formato `DD/MM/YYYY`). O campo de data no formulário é usado apenas como fallback quando a imagem não contém data legível.

O cabeçalho **"Hoje"** é reconhecido automaticamente: quando presente na imagem, a data de processamento (`datetime.now()`) é usada como data dos registros daquela seção.

Os registros exportados para o Google Sheets são ordenados por data (do mais antigo ao mais recente), independentemente da ordem em que aparecem na imagem.

### Interromper, Reiniciar e Encerrar

Vale para as versões Python e Rust.

- **Interromper processamento** aparece junto do botão de processar, nas duas abas, só durante um processamento, e pede confirmação.
- A leitura em andamento é encerrada na hora, tanto a dos arquivos de notas (sequencial ou paralelo) quanto a da imagem de dividendos, e nenhum outro arquivo começa. A tela mostra **Interrompendo** e, em poucos segundos, **Interrompido**. A primeira imagem lida depois de uma interrupção demora alguns segundos a mais.
- Um processamento interrompido não gera planilha, resultado nem estatística, e os parciais são apagados. As planilhas anteriores não mudam, a tabela que estava na tela volta identificada como anterior, e filtros e arquivos continuam preenchidos.
- Se a planilha final já estiver sendo gravada, o processamento termina normalmente.
- A aplicação faz um processamento por vez, entre notas e dividendos. Ao recarregar a página ou abrir outra janela, o andamento e o botão voltam a aparecer.
- **Reiniciar aplicação** e **Encerrar aplicação**, com um processamento em andamento, pedem confirmação, interrompem e só depois agem. Sem processamento, agem na hora.
- O botão é da página web; na linha de comando, use `Ctrl+C`.

![Botão Interromper processamento em notas](img/webapp_notes_interrupt_button.png)

![Botão Interromper processamento em dividendos](img/webapp_dividends_interrupt_button.png)

![Confirmação da interrupção](img/webapp_notes_interrupt_confirm.png)

![Processamento interrompido, com o resultado anterior](img/webapp_notes_interrupted.png)

**Reiniciar aplicação** sobe uma instância nova e recarrega a página (na versão Rust, do mesmo executável, sem recompilar). O rodapé mostra **Servidor iniciado em** com a data e a hora deste processo. Ao finalizar o uso, clique em **Encerrar aplicação** ou interrompa o servidor no terminal.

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
- `webapp_notes_interrupt_button.png`, `webapp_notes_interrupt_confirm.png`, `webapp_notes_interrupted.png`, `webapp_dividends_interrupt_button.png` (interrupção)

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
