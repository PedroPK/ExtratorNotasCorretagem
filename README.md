# 📊 Extrator Notas Corretagem

Aplicação para extrair dados de notas de negociação de PDFs da Bolsa de Valores Brasileira (B3), com versões em Python e Rust.

## Motivação

Para quem opera na bolsa de valores do Brasil (B3), um das aditividades que precisam ser feitas é controlar as operações feitas, para por exemplo calcular os Preços Médios, calcular Lucros e Prejuizos, declaração de Imposto de Renda, analisar a rentabilidade, etc.

Esse controle pode ser feito via aplicativos que acessam diretamente API`s da B3, mas na minha experiëncia individual, alguns registros fantasmas aparecem nesses aplicativos (não sei se por falha deles ou da própria B3). Ativos que já me desfiz ainda aparecem como se eu os tivesse em custódia, as quantidades de cotas são contabilizadas erradas, os preços médios também, isso mesmo em versões pagas.

Devido a essas frustrações, mantive um controle pessoal usando planilhas. Mas o trabalho de mante-las atualizadas é relativamente grande. E por isso criei essa aplicação, que consiga extrair dados diretamente na fonte: as Notas de Corretagem emitidas pela minha corretora (no caso a Clear).

Com esses dados extraidos, posso alimentar a planilha de controle original.


## 🚀 Quick Start para Novos Usuários

**Novo por aqui?** Leia o **[QUICKSTART.md](docs/QUICKSTART.md)** para instruções passo a passo de instalação e execução!

[![Quick Start](https://img.shields.io/badge/NEW%20USER-START%20HERE-blue?style=for-the-badge)](docs/QUICKSTART.md)

## Desenvolvimento com AI-DLC

O repositório usa [AI-DLC](https://github.com/awslabs/aidlc-workflows) com
configuração separada por IDE, porque Cursor e GitHub Copilot não podem
compartilhar o mesmo `AGENTS.md`:

- Cursor: branch de configuração `aidlc/cursor`
- VS Code com Copilot: branch de configuração `aidlc/vscode`
- Cada implementação: `feature/<assunto>` a partir do `main`
- `main`: código, docs e o registro `aidlc/`, sem harness

Cada desenvolvedor precisa instalar o comando `aidlc` seguindo o guia oficial.
Para começar uma implementação no Cursor:

```powershell
.\scripts\aidlc-start-feature.ps1 -Name <assunto> -Ide cursor
```

Antes de abrir o PR para o `main`, leia
**[docs/AIDLC_BRANCHES.md](docs/AIDLC_BRANCHES.md)** e rode
`.\scripts\aidlc-prepare-pr.ps1`. O PR não pode levar os arquivos de harness.

## ✨ Principais Características

- **Extração automática** de notas de negociação de PDFs
- **Filtro de ano** para processar seletivamente por ano do arquivo
- **Datas repetidas entre arquivos** entram uma vez só; continuação de página do mesmo pregão é preservada
- **Suporte a múltiplos formatos** (pasta de PDFs, arquivos ZIP, PDFs individuais)
- **Tratamento de PDFs protegidos** com senha
- **Progresso visual** com barra de progresso em tempo real
- **Mapeamento inteligente de ativos** para tickers B3
- **Log detalhado** com arquivo persistente
- **Dashboard de estatísticas** com histórico de tempo, modo escuro e blocos lado a lado
- **Exportação em múltiplos formatos** (CSV, Excel, JSON)
- **CLI moderno** com argumentos de linha de comando
- **Frontend web com drag and drop** para PDFs e ZIPs
- **Versão Rust experimental**, com interface web, CLI, dashboard e métricas separadas da versão Python
- **Estrutura organizada** com configurações em `resouces/`

## 🌐 Frontend Web

A página tem duas abas. Ao abrir, a primeira é **Notas de corretagem**. **Extrato de dividendos** fica ao lado, para o uso menos frequente de ler uma imagem de extrato.

### Executar a versão Rust

Instale o [Rust e o Cargo](https://www.rust-lang.org/tools/install) e, no Windows, as ferramentas de compilação C++ do Visual Studio. Na raiz do projeto:

```powershell
cd rust
cargo run --release --bin webapp -- --host 127.0.0.1 --port 18080
```

Use `--release`: sem ele, a leitura de uma imagem leva cerca de 14 s; com ele, cerca de 4 s (medido em um Mac Intel). A primeira compilação demora mais.

**Mac e Linux, antes de ler imagens de dividendos:** rode uma vez, na raiz do projeto, o comando abaixo. Ele baixa e confere os modelos (cerca de 31 MB) e o ONNX Runtime em `rust/ocr-assets/`. No Windows não é necessário.

```bash
cargo run --manifest-path rust/Cargo.toml --bin preparar_ocr
```

Acesse `http://127.0.0.1:18080`. A porta padrão do Rust é 8000; o exemplo usa 18080 para evitar conflitos. Interrompa com `Ctrl+C` e volte à raiz com `cd ..`.

A versão Rust ainda está em validação. O OCR de dividendos usa o mecanismo do Windows ou, no Mac e no Linux, os modelos do RapidOCR; quando não dá para ler a imagem, a tela informa o motivo. Cada envio pela página aceita até 50 MB (limite só da versão Rust). Para atualizar o código, pare o servidor e execute o comando novamente. Consulte os demais limites e comandos no [Quick Start](docs/QUICKSTART.md).

### Executar a versão Python

```bash
# 1) Ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# 2) Dependências Python
pip install -r resouces/requirements.txt

# 3) Iniciar interface web
python3 src/webapp.py
```

A URL `http://localhost:8010` abre sozinha no navegador. Para não abrir, use `python3 src/webapp.py --no-open-browser`.

Na versão Python, o OCR da imagem usa `rapidocr` e `onnxruntime`, instalados pelo pip, no Windows, no macOS e no Linux. Na primeira leitura o modelo em português é baixado sozinho.

### Interromper, Reiniciar e Encerrar

Vale para as versões Python e Rust.

**Interromper processamento** aparece junto do botão de processar, nas duas abas, só enquanto há um processamento em andamento. O clique pede confirmação, e o processamento continua enquanto a pergunta está aberta.

| Situação | O que acontece |
| --- | --- |
| Notas, depois de confirmar | A leitura dos arquivos em andamento é encerrada na hora, no modo sequencial e no paralelo, e nenhum outro começa. |
| Dividendos, depois de confirmar | A leitura da imagem é encerrada na hora. |
| Enquanto para | A tela mostra **Interrompendo** e passa a **Interrompido** quando a leitura foi encerrada, o que leva poucos segundos. Se não for possível encerrá-la, a tela informa a falha. |
| Depois de parado | Não há planilha, resultado nem registro nas estatísticas, e os parciais são apagados. As planilhas anteriores não mudam. A tabela que estava na tela volta, identificada como resultado anterior, e os filtros e arquivos escolhidos continuam preenchidos. |
| Planilha final já sendo gravada | O pedido não vale: o processamento termina e a tela avisa. |

A aplicação faz **um processamento por vez**, entre notas e dividendos. A outra aba avisa que há um em andamento. Ao recarregar a página, ou abri-la em outra janela, o andamento e o botão voltam a aparecer; depois de recarregar, a tabela anterior não volta.

**Reiniciar aplicação** sobe uma instância nova com o que está no disco (na versão Rust, o mesmo executável: para aplicar mudanças no código, pare o servidor e rode o `cargo` de novo). **Encerrar aplicação** desliga o servidor. Com um processamento em andamento, os dois pedem confirmação (**Interromper e reiniciar** ou **Interromper e encerrar**), recusam novos processamentos, esperam a parada e só então agem.

Na página web, a leitura de PDFs e imagens roda em processos leitores separados da aplicação, que são reaproveitados de um processamento para o outro e ficam parados na memória entre eles. Interromper encerra esses processos; por isso, a primeira imagem lida depois de uma interrupção demora alguns segundos a mais, enquanto o leitor de imagens é carregado de novo.

O botão vale para a página web. Na linha de comando, a interrupção continua sendo pelo `Ctrl+C` (veja [Barra de Progresso e Interrupção](#-barra-de-progresso-e-interrupção-ctrlc)).

#### Botão durante o processamento

![Botão Interromper processamento na aba de notas](docs/img/webapp_notes_interrupt_button.png)

![Botão Interromper processamento na aba de dividendos](docs/img/webapp_dividends_interrupt_button.png)

#### Confirmação

![Pergunta antes de interromper](docs/img/webapp_notes_interrupt_confirm.png)

#### Interrompido, com o resultado anterior

![Estado Interrompido com a tabela anterior](docs/img/webapp_notes_interrupted.png)

O rodapé mostra **Servidor iniciado em** com a data e a hora em que este processo subiu. Depois de um reinício, esse horário muda.

### Aba Extrato de dividendos

Serve para ler uma imagem do extrato da conta de investimentos e montar as colunas Data, Ticker, Tipo, Quantidade e Valor Recebido.

| Campo ou botão | Para que serve |
| --- | --- |
| Área **Solte aqui uma imagem do extrato** | Escolhe a imagem. Dá para clicar, arrastar ou colar com Ctrl/Cmd+V. |
| **Data de recebimento** | Opcional. Usada só quando a imagem não tem uma data legível. Formato `DD/MM/AAAA`. |
| **Processar imagem** | Roda o OCR e monta a tabela. |
| **Limpar seleção** | Tira a imagem escolhida e esconde o resultado anterior. |
| **Copiar para Google Sheets** | Copia o texto separado por tabulação. Cole direto na planilha. |
| **Ver preview** | Rola a página até a tabela. |
| **Interromper processamento** | Só aparece durante um processamento. Pede confirmação e descarta o que estava sendo processado. |
| **Reiniciar aplicação** | Sobe uma instância nova e recarrega a página. Com processamento em andamento, pede confirmação e interrompe antes. |
| **Encerrar aplicação** | Desliga o servidor. Com processamento em andamento, pede confirmação e interrompe antes. |
| Painel **Processamento** | Mostra o estado, a barra, `arquivos processados / total`, o tempo decorrido e a estimativa do restante. |

Datas no formato `DD/MM/AAAA` são lidas da imagem. O cabeçalho **Hoje** vira a data do processamento. A cópia sai da data mais antiga para a mais recente.

#### Tela inicial

![Aba de dividendos, sem imagem](docs/img/webapp_upload.png)

#### Imagem selecionada

![Imagem pronta para processar](docs/img/webapp_upload_selected.png)

#### Progresso

![Barra de progresso do extrato](docs/img/webapp_progress.png)

#### Resultado na tela

![Tabela do extrato](docs/img/webapp_preview.png)

#### Texto para o Google Sheets

![Texto tabulado do extrato](docs/img/webapp_sheets.png)

### Aba Notas de corretagem

Faz o mesmo trabalho da linha de comando: lê notas em PDF (soltas ou dentro de ZIP) e gera a planilha de operações.

Há duas origens, escolhidas no topo do formulário:

- **Pasta de entrada**: usa `resouces/inputNotasCorretagem/`, a mesma pasta da CLI. O texto do cartão informa quantos PDFs foram encontrados.
- **Enviar arquivos**: um ou mais PDFs ou ZIPs arrastados ou escolhidos no computador. Esses arquivos não substituem a pasta de entrada.

| Campo ou botão | Para que serve |
| --- | --- |
| **Ano** | Opcional. Processa só arquivos cujo nome contém esse ano. |
| **Ticker** | Opcional. Deixa na tabela só o ativo informado, por exemplo `PSSA3`. |
| **Ordem dos arquivos** | Nome, data de modificação ou data de criação. A mesma ordem da CLI (`--sort-by`). |
| **Processar notas** | Inicia a leitura e acompanha o progresso. |
| **Limpar** | Remove os arquivos enviados e esconde o resultado. Não apaga a pasta de entrada. |
| **Copiar linhas filtradas** | Copia as operações que atendem aos filtros, incluindo todas as páginas, com cabeçalho e tabulação para o Google Sheets. |
| **Copiar todas as operações** | Copia todas as operações, independentemente dos filtros ou da página exibida. |
| **Baixar planilha** | Aparece ao terminar. Baixa o arquivo gerado, em geral `.xlsx`, com todos os registros. |
| **Interromper processamento** | Só aparece durante um processamento. Pede confirmação e descarta o que estava sendo processado. |
| **Reiniciar aplicação** | Sobe uma instância nova e recarrega a página. Com processamento em andamento, pede confirmação e interrompe antes. |
| **Encerrar aplicação** | Desliga o servidor. Com processamento em andamento, pede confirmação e interrompe antes. |
| Painel **Processamento** | Barra, `processados / total`, tempo decorrido, estimativa restante e, durante a execução, instâncias e arquivos em processamento. |

A tabela permite filtrar cada coluna e escolher quantas linhas exibir por página. Os botões de cópia e download ficam junto ao resultado. Se o navegador não permitir a cópia, verifique a permissão da área de transferência ou baixe a planilha.

#### Pasta de entrada

![Aba de notas, usando a pasta configurada](docs/img/webapp_notes.png)

#### Arquivos enviados

![PDFs prontos para processar](docs/img/webapp_notes_upload.png)

#### Progresso das notas

A mensagem fica só em **Processando arquivo:**. Não há uma segunda linha repetindo o mesmo PDF.

![Contagem, tempo e o arquivo em leitura](docs/img/webapp_notes_progress.png)

#### Resultado e planilha

![Tabela das notas e botão de download](docs/img/webapp_notes_preview.png)

### Captura automática dos prints

```bash
python3 -m playwright install chromium
python3 tests/e2e/test_webapp_e2e.py
```

O teste sobe o servidor na porta 8010, em modo demonstração, e grava as imagens em `docs/img/`.

### Dashboard de estatísticas

Lê os JSON de cada execução em `resouces/output/stats` e mostra tempo total, médias por PDF, página e registro, além de um cartão por execução.
Cada nova execução registra o modo sequencial ou orquestrado e a quantidade de workers configurados (1 no modo sequencial). Execuções antigas sem esses dados aparecem como “Não registrado”.
Cada cartão mostra o tempo total da leitura e reconciliação dos PDFs; a exportação da planilha não está incluída.

```bash
python3 src/stats_webapp.py
```

A URL `http://127.0.0.1:8011` abre sozinha. Para não abrir, use `--no-open-browser`.

**Modo escuro** fica no canto do cabeçalho. A escolha fica salva no navegador. Sem uma escolha anterior, a página segue o tema do sistema.

Os blocos se acomodam lado a lado conforme a largura: o título com o texto, os cartões de resumo, o gráfico com os destaques e as execuções recentes. Em uma janela estreita, cada grupo volta a ficar em uma coluna.

#### Modo claro

![Dashboard de estatísticas em modo claro](docs/img/stats_dashboard_light.png)

#### Modo escuro

![Dashboard de estatísticas em modo escuro](docs/img/stats_dashboard_dark.png)

#### Execuções lado a lado

![Cartões de execução lado a lado](docs/img/stats_dashboard_runs.png)

## ✨ Filtro de Ano 🎯

Agora você pode processar seletivamente apenas PDFs de um ano específico!

```bash
# Processar todos os PDFs
python3 src/extratorNotasCorretagem.py

# Processar apenas PDFs de 2024
python3 src/extratorNotasCorretagem.py --year 2024

# Processar apenas PDFs de 2026 (formato curto)
python3 src/extratorNotasCorretagem.py -y 2026
```

Para mais detalhes, veja [docs/YEAR_FILTER.md](docs/YEAR_FILTER.md)

## 🎯 Filtro por Ticker

Agora também é possível extrair operações de um único ticker.

```bash
# Buscar apenas operações de PSSA3
python3 src/extratorNotasCorretagem.py --ticker PSSA3

# Atalho com -t
python3 src/extratorNotasCorretagem.py -t VALE3

# Combinar ano + ticker
python3 src/extratorNotasCorretagem.py --year 2024 --ticker PSSA3
```

## 🗂️ Ordenação de Arquivos

Por padrão, os PDFs são processados em ordem alfabética pelo nome. Use `--sort-by` para alterar:

```bash
# Padrão: ordem pelo nome do arquivo
python3 src/extratorNotasCorretagem.py

# Por data de modificação
python3 src/extratorNotasCorretagem.py --sort-by mtime

# Por data de criação
python3 src/extratorNotasCorretagem.py --sort-by ctime

# Atalho -s combinado com outros filtros
python3 src/extratorNotasCorretagem.py -y 2024 -t PSSA3 -s mtime
```

## 📅 Datas repetidas entre arquivos

Se a mesma data de pregão aparecer em mais de um PDF, a planilha fica com uma versão só.

- Páginas seguintes do mesmo arquivo, com a mesma data, são continuação da nota e entram todas.
- Entre arquivos, fica o conjunto com mais operações.
- Se a quantidade for igual, fica a primeira extração.
- As duas versões não são somadas: compras iguais no mesmo dia não se distinguem de uma nota repetida.

O log informa a data, o arquivo descartado e quantos registros saíram da contagem. O mesmo vale para a interface web, que usa esse processamento.

O plano para ler vários PDFs ao mesmo tempo, em workers, e aplicar essa regra só depois que todos terminam está em [docs/ARQUITETURA_ORQUESTRACAO.md](docs/ARQUITETURA_ORQUESTRACAO.md). A feature flag `orchestration.enabled` nasce desligada. Na CLI, `--orchestration` liga o caminho paralelo nesta execução e `--no-orchestration` força o laço sequencial. Na aba de notas, a caixa **Processamento paralelo** faz a mesma escolha.

## 🧪 Controle de Qualidade (QA/Testing)

ExtratorNotasCorretagem possui suite completa de testes automatizados e análise estática de código:

### ✅ Testes Automatizados (82 testes)
```bash
# Executar todos os testes
pytest tests/ -v

# Executar com relatório de cobertura
pytest tests/ --cov=src --cov-report=html

# Executar testes específicos
pytest tests/test_decimal_formatting.py -v  # v1.1.7
pytest tests/test_ticket_mapping.py -v      # v1.1.6
```

**Cobertura de Testes:**
- ✅ Mapeamento de tickers (v1.1.6)
- ✅ Formatação decimal (v1.1.7)
- ✅ Sorting de dados e tickers
- ✅ Exportação em múltiplos formatos (CSV, XLSX, JSON)
- ✅ Padrões de regex de extração
- ✅ Formatação de logs
- ✅ Datas repetidas entre arquivos (`TestSobreposicaoDeDatas`)

[Ver documentação completa de testes →](docs/TESTING.md)

### 🔍 Análise Estática (SAST)

ToolKit completo para análise de código e segurança:

```bash
# Executar análise SAST completa
python3 analyze_sast.py

# Ou ferramentas individualmente:
ruff check src/              # Linting (PEP8, imports, naming)
bandit -r src/              # Segurança (vulnerabilities)
black --check src/          # Formatação de código
mypy src/                   # Type checking (opcional)
```

**Status Atual:**
- **Ruff**: ✅ 0 issues (linting compliance)
- **Black**: ✅ 100% formatado (line-length=100)
- **Bandit**: ✅ 0 vulnerabilidades (segurança)
- **mypy**: ⚠️ Partial (type hints opcionais)

[Relatório completo →](docs/SAST_RESULTS.md) | [Referência rápida →](docs/SAST_QUICK_REFERENCE.md)

### 📊 Metricas de Qualidade

```
Code Quality (Ruff):     ✅ 100% compliant
Security (Bandit):       ✅ 0 vulnerabilities
Formatting (Black):      ✅ 100% formatted
Type Hints (mypy):       ⚠️ 50% coverage (optional)
Test Coverage:           ✅ 82 tests passing
```

## 📋 Requisitos

- Python 3.8+
- pip (gerenciador de pacotes Python)

## 🚀 Instalação Extra Rápida

Para instruções completas, veja **[docs/QUICKSTART.md](docs/QUICKSTART.md)**

```bash
# 1. Clone
git clone <repo-url>
cd ExtratorNotasCorretagem

# 2. Ambiente virtual
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 3. Dependências
pip install -r resouces/requirements.txt

# 4. Execute
python3 src/extratorNotasCorretagem.py
```

## ⚙️ Configuração

O arquivo **`resouces/application.properties`** contém todas as configurações:

```properties
# Senha para PDFs protegidos
pdf.password=[SUA_SENHA_AQUI]

# Nível de log (DEBUG, INFO, WARNING)
logging.level=INFO

# Formato de saída (csv, xlsx, json)
output.format=csv

# Entrada de PDFs
input.folder=../resouces/inputNotasCorretagem

# Saída de dados
output.folder=../resouces/output

# Pasta de logs
logs.folder=../resouces/output/logs
```

## 📂 Estrutura do Projeto

```
ExtratorNotasCorretagem/
├── src/
│   ├── extratorNotasCorretagem.py      # Script principal
│   ├── stats_webapp.py                  # Dashboard de estatísticas
│   └── config.py                        # Gerenciador de configuração
├── resouces/                            # ✨ Todos os recursos aqui
│   ├── application.properties           # ⚙️ Configuração
│   ├── requirements.txt                 # 📦 Dependências
│   ├── inputNotasCorretagem/            # 📥 PDFs/ZIPs de entrada
│   └── output/
│       ├── dados_extraidos_*.csv        # 📊 CSVs gerados
│       ├── logs/
│       │   └── extracao_*.log           # 📋 Logs detalhados
│       └── stats/
│           └── execucao_*.json          # ⏱️ Estatísticas por execução
├── docs/                                # 📚 Documentação
│   ├── QUICKSTART.md                    # 🚀 Guia rápido (comece aqui!)
│   ├── TESTING.md                       # 🧪 Documentação de testes
│   ├── SAST_RESULTS.md                  # 📊 Relatório SAST
│   ├── SAST_QUICK_REFERENCE.md          # 🔧 Referência de comandos
│   ├── YEAR_FILTER.md
│   ├── ARQUITETURA_ORQUESTRACAO.md      # Plano de fila, workers e deduplicação
│   ├── IMPLEMENTATION_SUMMARY.md
│   └── ANALISE_ESTRUTURA_PDFS.md
├── README.md                            # Este arquivo
├── .gitignore
└── .git
```

## 💻 Como Usar

### Opção 1: Processar TODOS os PDFs

```bash
python3 src/extratorNotasCorretagem.py
```

### Opção 2: Processar apenas PDFs de um ano específico

```bash
# Usar --year seguido do ano
python3 extratorNotasCorretagem.py --year 2024

# Ou usar o atalho -y
python3 extratorNotasCorretagem.py -y 2026
```

**Requisitos para o filtro de ano:**
- O arquivo PDF **deve conter o ano** no nome
- Padrões válidos: "Clear **2024** 04 Abril.pdf", "Arquivo_**2026**_janeiro.pdf"
- O filtro detecta automaticamente anos entre 1900-2099

**Exemplo de resultado com filtro:**
```bash
$ python3 extratorNotasCorretagem.py --year 2024
🔍 Filtro de ano ativo: 2024
📥 Total estimado de PDFs para processar: 92
📥 Processando PDFs: 0/12  # Apenas 12 PDFs de 2024 encontrados
✓ Arquivos processados com sucesso: 12
⏭️ Arquivos ignorados (fora do filtro de ano): 80
📈 Total de registros extraídos: 245
```

Para mais detalhes sobre o filtro, veja [docs/YEAR_FILTER.md](docs/YEAR_FILTER.md)

### Adicione seus PDFs

Coloque seus arquivos PDF ou ZIP na pasta `resouces/inputNotasCorretagem/`

```bash
# Exemplo: Adicione um ZIP com notas de negociação
cp notas_corretagem.zip resouces/inputNotasCorretagem/
```

### Execute o script

### 3. Acompanhe o progresso

O script exibirá:
- 🚀 Início do processamento
- 📦 Tipo de entrada (Pasta/ZIP)
- 📄 Progresso de extração com barra visual
- 📊 Resumo final com estatísticas

### Exemplo de Saída:

```
15/02/2026 16:04:34 - INFO - ============================================================
15/02/2026 16:04:34 - INFO - 🚀 INICIANDO PROCESSAMENTO
15/02/2026 16:04:34 - INFO - ============================================================
15/02/2026 16:04:34 - INFO - 📦 Modo: Arquivo ZIP - notas_corretagem.zip
15/02/2026 16:04:34 - INFO -    Total de PDFs encontrados: 5

[████████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░]  35% 2/5  nota_001.pdf

15/02/2026 16:04:45 - INFO - ============================================================
15/02/2026 16:04:45 - INFO - 📊 RESUMO DO PROCESSAMENTO
15/02/2026 16:04:45 - INFO - ============================================================
15/02/2026 16:04:45 - INFO - ✓ Arquivos processados com sucesso: 5
15/02/2026 16:04:45 - INFO - 📈 Total de registros extraídos: 127
15/02/2026 16:04:45 - INFO - ============================================================
```

## 🗂️ Saída Gerada

Os dados extraídos são salvos em `output/` nos formatos configurados:

### Exemplo de CSV:
```csv
Data,Ticker,Operação,Quantidade,Preço
04/05/2021,CPLE3,C,25,5.50
04/05/2021,NEOE3,C,5,26.00
04/05/2021,VALE3,V,10,100.50
```

## � Arquivos de Log

Os logs de cada execução são salvos automaticamente em `resouces/output/logs/`:

```bash
resouces/output/logs/
├── extracao_20260216_140643.log   # Log da extração de 2024-02-16 14:06:43
├── extracao_20260216_140704.log   # Log da extração de 2024-02-16 14:07:04
└── ...
```

**Formato do arquivo de log:**
```
16/02/2026 14:06:43 - INFO - 📂 Diretório de entrada: ../resouces/inputNotasCorretagem
16/02/2026 14:06:43 - INFO - ✓ Pasta encontrada. Processando...
16/02/2026 14:06:43 - INFO - 🚀 INICIANDO PROCESSAMENTO
16/02/2026 14:06:43 - INFO - 📥 Total estimado de PDFs para processar: 91
...
```

Para ajustar o nível de detalhe dos logs, edite `application.properties`:
```properties
logging.level=DEBUG   # Máximo detalhe
logging.level=INFO    # Padrão (recomendado)
logging.level=WARNING # Apenas avisos
```

## �🔒 PDFs Protegidos

Se os PDFs estiverem protegidos com senha:

1. Abra `resouces/application.properties`
2. Configure `pdf.password=sua_senha_aqui`
3. Execute o script normalmente

Escreva a senha só no seu computador. O `application.properties` é versionado com `pdf.password` vazio: não faça commit desse arquivo com a senha preenchida, nem escreva a senha no código. Os scripts de `src/validations/` também a leem da configuração.

## 🛠️ Estrutura dos Dados Extraídos

| Campo | Descrição | Exemplo |
|-------|-----------|---------|
| Data | Data do pregão | 04/05/2021 |
| Ticker | Código do ativo (B3) | CPLE3 |
| Operação | Compra (C) ou Venda (V) | C |
| Quantidade | Número de ações | 25 |
| Preço | Preço unitário | 5.50 |

## 📊 Funcionalidades Técnicas

### Logging
- Logs automáticos de todas as operações
- Avisos para PDFs com problemas
- Erros detalhados para debugging

### Tratamento de Erros
- PDFs protegidos com senha
- Arquivos corrompidos
- Formatos inesperados
- Continua processamento em erros não críticos

### Performance
- Processamento paralelo de múltiplos PDFs
- Barra de progresso em tempo real
- Otimizado para grandes volumes

## 🐛 Troubleshooting

### Fuzzy Matching - Não encontra um ativo mapeado

**Sintoma**: Um ativo está no `tickerMapping.properties` mas não é encontrado durante a extração.

**Causa comum**: A similaridade é muito baixa ou o nome no mapeamento é muito diferente.

**Solução**:
1. Verifique o arquivo `tickerMapping.properties` para ver como o ativo está mapeado:
   ```bash
   grep "seu_ativo" resouces/tickerMapping.properties
   ```

2. Compare a normalização:
   - Seu mapeamento: `"SUZANOPAPEL ONNM"`
   - Texto no PDF: `"SUZANO PAPEL ON NM"`
   - A diferença é apenas espaçamento → Fuzzy matching deve resolver (Estágios 3 ou 5)

3. Se ainda não funcionar, ajuste o threshold:
   - Reduza para 0.70 (70%) em `_fuzzy_match_asset_name` para ser mais permissivo
   - Reduza para 0.80 (80%) em `_string_similarity` para aceitar variações maiores

4. Ou adicione uma entrada de correspondência exata no `DE_PARA_TICKERS` hardcoded:
   ```python
   DE_PARA_TICKERS = {
       "SUZANO PAPEL ON NM": "SUZB3",  # Adicione aqui
       # ...
   }
   ```

### Nomes de ativos não aparecem na saída

**Sintoma**: Uma operação com ativo válido foi processada mas não aparece no CSV/XLSX.

**Causa comum**: O ticker não foi resolvido (retornou `None` no Estágio 6).

**Solução**:
1. Ative `logging.level=DEBUG` em `application.properties`
2. Re-execute: `python3 src/extratorNotasCorretagem.py`
3. Procure no log por mensagens de erro relacionadas àquele ativo
4. Verifique se o nome aparece em `resouces/all_descriptions.txt` (lista de todos os nomes extraídos)

### Falsos positivos (tickers incorretos)

**Sintoma**: Um ativo está mapeado para o ticker errado.

**Causa**: Fuzzy matching foi muito permissivo (threshold muito baixo).

**Solução**:
1. Aumente o threshold:
   - Em `_fuzzy_match_asset_name`: mudee `0.70` para `0.80` ou `0.85`
   - Em `_string_similarity`: mude `0.85` para `0.90` ou `0.95`

2. Verifique e corrija o mapeamento em `tickerMapping.properties`

3. Se o problema é com um ativo específico, adicione uma entrada exata no topo de `DE_PARA_TICKERS`:
   ```python
   DE_PARA_TICKERS = {
       "NOME_CORRETO": "TICKER_CORRETO",  # Adicione no topo para prioridade
       # ... resto dos mappings
   }
   ```

---

### "ModuleNotFoundError: No module named 'pdfplumber'"
```bash
pip install -r requirements.txt
```

### "Pasta não encontrada"
Certifique-se de que a pasta `resouces/inputNotasCorretagem/` existe.

### "PDF protegido"
1. Configure a senha em `application.properties`
2. Ou exporte o PDF sem proteção

## 📝 Log

Os logs detalhados são exibidos no console com formato:
```
[DATA HORA] - [NÍVEL] - [MENSAGEM]
```

Exemplo:
```
15/02/2026 16:04:34 - INFO - 📄 Processando arquivo: nota_001.pdf
15/02/2026 16:04:35 - DEBUG -    Total de páginas: 3
```

## 🧭 Barra de Progresso e Interrupção (Ctrl+C)

Esta seção trata da linha de comando. Na página web, use o botão [Interromper processamento](#interromper-reiniciar-e-encerrar), que descarta os resultados parciais.

- A barra de progresso agora mostra o progresso global: total de PDFs detectados (em pasta e dentro de ZIPs) e avanço geral.
- Para interromper o processamento a qualquer momento pressione `Ctrl+C` (Command+C no macOS Terminal também envia SIGINT).

Comportamento ao interromper:
- O script captura SIGINT/KeyboardInterrupt e finalizará de forma controlada após o PDF em processamento ser concluído.
- Dados já extraídos serão mantidos e exportados parcialmente quando houver extrações disponíveis.
- Caso queira abortar imediatamente (sem salvar), pressione `Ctrl+C` novamente para forçar a saída.

Se quiser um comportamento diferente (por exemplo salvar a cada N arquivos), posso adicionar flush periódico ou checkpoints.


## 🧠 Fuzzy Matching para Resolução Robusta de Tickers

O extrator implementa uma estratégia sofisticada de **matching fuzzy** para resolver nomes de ativos em tickers B3, mesmo quando há variações de formatação, espaçamento ou nomenclatura.

### Por que Fuzzy Matching é Necessário?

Notas de corretagem frequentemente contêm variações no nome dos ativos:
- **Espaçamento diferente**: "SUZANO PAPEL ON NM" vs "SUZANOPAPEL ONNM"
- **Abreviações inconsistentes**: "EMBRAER" vs "EMBRAER ON NM"
- **Erros de digitação**: "BRASKEN" vs "BRASKEM"
- **Formatos mistos**: "Vale ON" vs "VALE ON NM"

### Como Funciona: Pipeline de 6 Estágios

O processo de extração de ticker segue uma estratégia progressiva (veja [src/extratorNotasCorretagem.py](src/extratorNotasCorretagem.py#L350)):

| Estágio | Método | Descrição |
|---------|--------|-----------|
| **1** | Padrão Regex | Busca "4 letras + 2 dígitos" (ex: VALE3) direto no texto |
| **2** | Correspondência Exata (hardcoded) | Verifica `DE_PARA_TICKERS` com normalização (sem variações de espaço/case) |
| **3** | **Fuzzy (hardcoded)** ⭐ | Usa word-intersection no `DE_PARA_TICKERS` (veja [_fuzzy_match_asset_name](src/extratorNotasCorretagem.py#L310)) |
| **4** | Correspondência Exata (arquivo) | Busca correspondência exata no arquivo `tickerMapping.properties` |
| **5** | **Fuzzy (arquivo)** ⭐ | Usa word-intersection no arquivo `tickerMapping.properties` |
| **6** | **Similaridade de String** ⭐ | `difflib.SequenceMatcher` com threshold 85% (veja [_string_similarity](src/extratorNotasCorretagem.py#L336)) |

### Técnicas Fuzzy Implementadas

#### 1. **Word-Intersection Heuristic** ([_fuzzy_match_asset_name](src/extratorNotasCorretagem.py#L310))
```python
def _fuzzy_match_asset_name(cell_text: str, mapping_name: str) -> bool:
    """
    Extrai palavras significativas de ambos os lados.
    Aceita match se:
    - ≥70% das palavras do mapeamento estão presentes NA célula, OU
    - Há ≥2 palavras em comum
    """
```

**Exemplo:**
- Célula: "SUZANO PAPEL ON NM"
- Mapeamento: "SUZANO ON NM"
- Palavras em comum: 3/3 = 100% ✓ **MATCH**

- Célula: "SUZANO PAPEL ON NM"
- Mapeamento: "SUZANOPAPEL ONNM"
- Após normalização e tokenização: words(célula) ∩ words(mapping) ≥ 0.70 ✓ **MATCH**

#### 2. **String Similarity Fallback** ([_string_similarity](src/extratorNotasCorretagem.py#L336))
```python
def _string_similarity(a: str, b: str) -> float:
    """
    Usa Python's difflib.SequenceMatcher.ratio() para calcular similaridade (0..1).
    Threshold: 0.85 (85% de similaridade).
    Útil para pegar erros de digitação e pequenas variações.
    """
```

**Exemplo:**
- "BRASKEN" vs "BRASKEM" → similaridade ≈ 0.86 ✓ **MATCH** (acima de 0.85)
- "PETROB3" vs "PETROBRAS" → similaridade ≈ 0.70 ✗ **NÃO MATCH** (abaixo de 0.85)

#### 3. **Text Normalization** ([_normalize_text_for_comparison](src/extratorNotasCorretagem.py#L269))
```python
def _normalize_text_for_comparison(text: str) -> str:
    """
    Remove variações superficiais:
    1. Convert para MAIÚSCULAS
    2. Remove múltiplos espaços → espaço único
    3. Remove hífens (substitui por espaço)
    4. Remove caracteres especiais (mantém apenas A-Z, 0-9, espaço)
    """
```

**Exemplo:** `"Suzano-Papel  ON/NM"` → `"SUZANO PAPEL ON NM"`

### Caso de Uso Real: Resolvendo SUZANO (20/07/2018)

A venda de SUZANO estava faltando na extração. Análise mostrou:

1. **PDF contém**: "SUZANO PAPEL ON NM 1 40,00 40,00 D"
2. **Célula extraída**: "SUZANO PAPEL ON NM"
3. **Mapeamento tinha**: "SUZANOPAPEL ONNM=SUZB3"
4. **Correspondência exata falharia** (espaçamento diferente)
5. **Fuzzy matching (Estágio 5) resolve**:
   ```
   _fuzzy_match_asset_name("SUZANO PAPEL ON NM", "SUZANOPAPEL ONNM")
   → words(cell): {"SUZANO", "PAPEL", "ON", "NM"}
   → words(mapping): {"SUZANOPAPEL", "ONNM"}
   → Após tokenização/normalização: word intersection = {"SUZANO", "ON"...}
   → Resultado: MATCH ✓ → Retorna SUZB3
   ```

### Benefícios da Abordagem

✅ **Uma única entrada de mapeamento** trata múltiplas variações (não precisa duplicar "SUZANO PAPEL ON NM" e "SUZANOPAPEL ONNM")

✅ **Robusto a mudanças** que PDFplumber pode introduzir ao extrair texto

✅ **Baseado em stdlib** (apenas `difflib`), sem dependências externas pesadas

✅ **Progressivo** — tenta soluções simples primeiro (exata), depois sofisticadas (fuzzy), depois fallback (similaridade)

✅ **Configurável** — thresholds podem ser ajustados para maior/menor tolerância

### Ajustando Thresholds de Fuzzy Matching

Para modificar a sensibilidade do fuzzy matching, edite em [src/extratorNotasCorretagem.py](src/extratorNotasCorretagem.py#L310):

```python
# Linha ~318: Alterar threshold de word-intersection
return match_percentage >= 0.70 or len(common_words) >= 2
#                         ^^^^  Aumentar para 0.80 para ser mais restritivo

# Linha ~338: Alterar threshold de similaridade
if sim >= 0.85:
#       ^^^^  Aumentar para 0.90 para ser mais restritivo
```

---

## 🧹 Sanitização e Validação de Tickers

O script `sanitize_tickers.py` valida e corrige automaticamente os mapeamentos de tickers contra as regras de nomenclatura da B3.

### Por que Sanitizar?

A B3 segue regras rigorosas de nomenclatura para tickers:
- **ON** (Ordinária) deve terminar em **3**
- **PN/PNA** (Preferencial) deve terminar em **4 ou 5**
- **PNB** (Preferencial B) deve terminar em **5 ou 6**
- Exceções legítimas: ISINs (0P*), fundos e classes especiais

Mapeamentos incorretos podem comprometer a qualidade dos dados extraídos.

### Como Usar

#### Modo 1: Apenas Validar (Verificar Problemas)
```bash
python3 src/sanitize_tickers.py
```

Exibe todos os tickers que não seguem as regras B3:
```
🔍 VALIDANDO MAPEAMENTOS DE TICKERS
================================================================================

❌ JBS ON                            → JBSS32     (ON deve terminar em 3 (não em 2))

Total de mapeamentos analisados: 225
Total de problemas encontrados: 1
```

#### Modo 2: Corrigir Automaticamente (--fix)
```bash
python3 src/sanitize_tickers.py --fix
```

Detecta problemas E corrige usando uma lista de exceções conhecidas:
```
🔍 VALIDANDO MAPEAMENTOS DE TICKERS
================================================================================

❌ JBS ON                            → JBSS32     (ON deve terminar em 3 (não em 2))
   ✓ Corrigido para: JBSS3

Aplicando 1 correção(ões)...
  ✓ JBS ON                           JBSS32     → JBSS3

✅ Arquivo atualizado: resouces/tickerMapping.properties
```

#### Modo 3: Gerar Relatório em CSV (--report)
```bash
python3 src/sanitize_tickers.py --report
```

Cria um arquivo CSV com todos os problemas encontrados:
```
📄 Gerando relatório: resouces/ticker_sanitization_report_20260219_184959.csv
✓ Relatório criado com 4 entrada(s)
```

**Conteúdo do CSV:**
```csv
Descrição,Ticker Atual,Tipo de Problema,Sugestão
JBS ON,JBSS32,ON deve terminar em 3 (não em 2),JBSS3
ABC BRASIL PN,ABCB2,PN deve terminar em 4/5/6 (não em 2),ABCB4
EQUATORIAL ON,EQPA5,⚠️ ON termina em 5 (esperado 3 - possível classe especial),EQPA3
UNIPAR ON,UNIP6,⚠️ ON termina em 6 (esperado 3 - possível classe especial),UNIP3
```

### Exceções Conhecidas e Classes Especiais

O script reconhece automaticamente tickers que não seguem o padrão:

| Descrição | Ticker | Tipo | Motivo |
|-----------|--------|------|--------|
| BRASIL ON | EVEB31 | ON | FII ou classe especial |
| CESP ON | CESP6 | ON | Classe especial |
| COELBA ON | CEEB5 | ON | Classe especial |
| AZUL PN | 0P0000U99Z | PN | Código ISIN |
| TIM ON | 0P0001N5CL | ON | Código ISIN |
| EQUATORIAL ON | EQPA3 | ON | Classe especial |
| UNIPAR ON | UNIP3 | ON | Classe especial |

**ISINs** (começando com 0P) e **fundos** (terminando em 11) são automaticamente aceitos como exceções.

### Lógica de Correção (--fix)

O script usa uma estratégia de **duas camadas** para corrigir:

1. **Exceções Conhecidas** (prioridade alta)
   - Se o ativo está na lista de exceções, usa o valor correto dela
   - Exemplo: JBS ON com erro (JBSS32) → corrigido para JBSS3

2. **Web Scraping via B3 API** (fallback)
   - Se não achou nas exceções, tenta buscar o ticker correto pela API
   - Menos confiável pois a B3 API pode retornar valores incorretos

### Adicionando Novas Exceções

Para adicionar novas exceções conhecidas, edite [src/sanitize_tickers.py](src/sanitize_tickers.py#L32):

```python
self.exceptions = {
    'BRASIL ON': 'EVEB31',
    'CESP ON': 'CESP6',
    # Adicione aqui:
    'NOVO ATIVO ON': 'NOVO3',  # seu novo mapeamento
}
```

Salve e execute novamente com `--fix`.

### Casos de Uso Comuns

**Caso 1: Mapeamento incorreto foi gerado pela API B3**
```bash
python3 src/sanitize_tickers.py --fix
# Corrige automaticamente usando as exceções
```

**Caso 2: Auditar a integridade dos mapeamentos**
```bash
python3 src/sanitize_tickers.py --report
# Gera CSV com todos os problemas para revisão manual
```

**Caso 3: Integrar com CI/CD**
```bash
python3 src/sanitize_tickers.py
if [ $? -eq 0 ]; then
  echo "✅ Tickers validados com sucesso"
else
  echo "❌ Problemas encontrados nos tickers"
  exit 1
fi
```

---

## 📄 Mapeamento de Ativos

O mecanismo de mapeamento no arquivo `src/extratorNotasCorretagem.py` converte nomes de ativos em tickers:

```python
DE_PARA_TICKERS = {
    "COPEL ON ED N1": "CPLE3",
    "NEOENERGIA ON NM": "NEOE3",
    "VALE ON": "VALE3",
    # ... adicione mais conforme necessário
}
```

### Como gerar/atualizar `resouces/tickerMapping.properties`

Este projeto inclui um utilitário para gerar e atualizar o arquivo de mapeamento de ativos para tickers B3.

- Arquivo gerado/atualizado: `resouces/tickerMapping.properties`
- Script: `src/gerar_ticker_mapping.py`

O script atualmente executa um conjunto de exemplos integrados e salva/atualiza o arquivo de mapeamento.
Para gerar o arquivo (modo rápido):

```bash
# Executa o gerador (usa exemplos embutidos e atualiza resouces/tickerMapping.properties)
python3 src/gerar_ticker_mapping.py
```

Executar a partir das Notas (PDFs) — recomendação automatizada
-------------------------------------------------------------

Após instalar as dependências, você pode gerar o mapeamento automaticamente a partir
das Notas de Corretagem com o helper `scripts/setup_and_generate.sh`:

```bash
# Cria um venv, instala dependências e executa o gerador usando os PDFs
./scripts/setup_and_generate.sh 2018
```

O script criará um ambiente virtual `.venv`, instalará o conteúdo de `resouces/requirements.txt`
e executará `src/gerar_ticker_mapping.py --from-pdf --year 2018`.

Se preferir executar manualmente em um ambiente já preparado:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r resouces/requirements.txt
python3 src/gerar_ticker_mapping.py --from-pdf --year 2018
```

Saída esperada:
- Mensagens no console indicando os ativos processados
- Arquivo `resouces/tickerMapping.properties` criado/atualizado

Observações e próximos passos:
- Para gerar a partir das descrições reais extraídas dos PDFs (integração completa), o script possui um placeholder `--from-pdf` que será usado quando integrado com o extractor principal. No momento, ele não extrai automaticamente as descrições dos PDFs — você pode executar o script e fornecer uma lista de descrições no próprio arquivo ou melhorar o script para ler as saídas do `extratorNotasCorretagem.py`.
- Você pode editar manualmente `resouces/tickerMapping.properties` para corrigir ou adicionar mapeamentos.

Formato do arquivo `resouces/tickerMapping.properties`:

```
# Comentários começam com #
# Formato: DESCRICAO_DO_ATIVO=TICKER
Embraer ON NM=EMBR3
Vale ON NM=VALE3
Cosan ON NM=CSAN3
```

Após atualizar o `tickerMapping.properties`, re-execute o extractor para que as novas regras sejam aplicadas:

```bash
python3 src/extratorNotasCorretagem.py --year 2018
```

Se quiser que eu integre o modo `--from-pdf` diretamente (o script extrairia automaticamente as descrições dos PDFs e geraria o mapeamento), diga e eu implemento essa integração.

## 📝 Release Notes

As notas de correções e o histórico de versões foram movidos para:

- [docs/RELEASE_NOTES.md](docs/RELEASE_NOTES.md)

## 🤝 Contribuindo

1. Faça um fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está licenciado sob a MIT License - veja o arquivo LICENSE para detalhes.

## 👤 Autor

Pedro ([@pedropk](https://github.com/pedropk))

## 🙏 Agradecimentos

- Comunidade Python
- Biblioteca pdfplumber
- B3 (Bolsa de Valores Brasileira)

## 📮 Suporte

Para dúvidas ou problemas, abra uma issue no GitHub ou envie um email.

---

**Última atualização:** 23/12/2026  
**Versão:** 1.8.0
