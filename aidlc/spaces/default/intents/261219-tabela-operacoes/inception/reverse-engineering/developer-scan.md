## Developer Code Scan Results

### Scan Coverage
- **Analisado em profundidade**: `src/`; `src/validations/`; `tests/`; `tests/e2e/`; `scripts/`; `docs/`; `resouces/` (arquivos de configuração e dependências, sem abrir entradas financeiras nem resultados); `.gitignore` (regras do projeto, desconsiderando sua seção marcada AI-DLC); `.bandit`; `pyproject.toml`; `pytest.ini`; README e changelog do projeto.
- **Apenas consultado superficialmente**: arquivos de mapeamento de ativos em `src/resouces/` e `resouces/` (estrutura e finalidade identificadas; valores não revisados linha a linha). Binários de documentação/fixtures foram tratados como recursos, não como código.
- **Deixado de fora**: instalação e workspace AI-DLC (`.aidlc/`, `aidlc/`, harnesses `.cursor/` e `.vscode/`, conteúdo AI-DLC identificado em `.github/`, o conteúdo AI-DLC de `AGENTS.md` e a seção AI-DLC marcada em `.gitignore`); arquivos ignorados ou dados de entrada/saída, incluindo PDFs/ZIPs e imagens de entrada, planilhas/CSVs/JSON/logs gerados, pastas de saída, screenshots em `docs/img/`, fixtures binários E2E, caches Python/pytest/mypy, ambiente virtual, repositório `.git`, dependências instaladas e saídas de build. Nenhum conteúdo dessas áreas foi aberto.

### Pacotes Encontrados
- `src/` — aplicação e módulos planos — Python — extração de notas, interface web, estatísticas, configuração, mapeamento e orquestração.
- `src/validations/` — ferramentas auxiliares — Python — scripts exploratórios de extração, mapeamento, validação e depuração; não são necessários à execução principal.
- `tests/` — testes — Python/pytest — testes unitários e de integração com fakes/mocks; inclui cenários E2E Playwright em `tests/e2e/`.
- `scripts/` — automação auxiliar — Python — geração de mapeamentos a partir de PDFs e execução de verificações SAST.
- `resouces/` — configuração e recursos — `.properties`, texto e requisitos — configurações, mapeamentos de ativos e diretórios de entrada/saída.
- `docs/` — documentação — Markdown — operação, filtros, testes, SAST e desenho da orquestração.

### Sistema de Build
- **Tipo**: projeto Python executável diretamente; dependências instaladas via pip; não foi encontrado sistema de empacotamento ou build de aplicação.
- **Arquivos de configuração**: `resouces/requirements.txt`, `pyproject.toml` (Ruff, Black, mypy e pytest), `pytest.ini`, `.bandit`, `resouces/application.properties`, `.gitignore`.
- **Dependências de build**: não há build. `src/extratorNotasCorretagem.py` é o núcleo usado pela CLI e pela interface; `src/webapp.py` consome o núcleo, configuração e orquestração; `src/stats_webapp.py` consome `execution_stats.py`; `orchestration.py` integra o processamento do núcleo. A lista externa está em `resouces/requirements.txt`.

### APIs Descobertas
- HTTP/FastAPI — `src/webapp.py` — página `/`; endpoints de processo, upload, jobs, sistema e download detalhados em `api-documentation.md`.
- HTTP/FastAPI — `src/stats_webapp.py` — página `/` e histórico `GET /api/history`.
- CLI — `src/extratorNotasCorretagem.py` — processamento por pasta/ZIP/PDF com filtros e seleção de ordenação; argumentos documentados no README e nos próprios módulos.
- API externa — `src/gerar_ticker_mapping.py` — integração opcional de consulta externa de ticker e recursos de scraping; o uso e o contrato dependem dos fornecedores consultados pelo código.

### Frameworks e Bibliotecas
- Python 3.8+ — runtime indicado na documentação e configuração de lint — aplicação e scripts.
- FastAPI e Uvicorn — dependências declaradas como `>=0.115.0` e `>=0.30.0` — APIs e servidor web.
- pandas `>=2.0.0`, pdfplumber `>=0.10.3`, tqdm `>=4.65.0`, openpyxl `>=3.0.0` — DataFrames, leitura de PDF, progresso e planilhas.
- Pillow `>=10.0.0`, rapidocr `>=3.0.0`, onnxruntime `>=1.17.0` — processamento de imagem e OCR de dividendos.
- requests `>=2.25.1` — integrações HTTP auxiliares.
- python-multipart `>=0.0.9`, httpx `>=0.27.0` — upload multipart e suporte a testes/cliente HTTP.
- pytest `>=7.0.0` e pytest-cov `>=4.0.0` — testes e cobertura declarada.
- Playwright — usado pelos testes E2E; não aparece na lista de requisitos examinada.
- Versões são limites mínimos, sem lockfile observado.

### Cobertura de Testes
- **Diretórios**: `tests/` e `tests/e2e/`; há também scripts legados em `src/validations/`.
- **Frameworks**: pytest; FastAPI `TestClient`; Playwright Sync API nos E2E.
- **Configuração de cobertura**: `pytest.ini` configura `source=src` e exclusões de ambientes/cache; `pyproject.toml` também define opções do pytest. Não foi executada a suíte nem aferida cobertura nesta análise.
- A suíte contém testes para extração/deduplicação, dados, mapeamentos, formatação, endpoints, OCR e orquestração. Testes web verificam o conteúdo tabulado retornado, mas não foi localizada cobertura direta do clique no botão e da escrita efetiva na área de transferência.

### Indicadores de Qualidade
- **Linting/formatação/tipos**: Ruff, Black e mypy configurados em `pyproject.toml`; Ruff exclui `src/validations/` e `scripts/`. A documentação de SAST relata resultados antigos, não verificados nesta execução.
- **Scripts de qualidade**: `scripts/run_tests.sh`, `scripts/run_sast.sh`, `scripts/analyze_sast.py` e `scripts/setup_and_generate.sh`; os dois primeiros podem instalar dependências ou gravar relatórios ao executar e não foram executados.
- **CI/CD**: não foi identificado pipeline de CI de aplicação nos arquivos examinados. Conteúdo AI-DLC em `.github/` foi excluído da análise do produto.
- **Documentação**: README e guias extensos, mas há divergências entre documentos/versões e trechos de referência desatualizados; detalhes em `code-quality-assessment.md`.

### Sinais de Dívida Técnica
- `src/extratorNotasCorretagem.py` e `src/webapp.py` são módulos muito extensos e acumulam responsabilidades.
- Há tratamento amplo de exceções em caminhos diversos de extração e scripts auxiliares; alguns scripts ignoram erros ou os convertem em resultado vazio.
- `src/validations/` inclui ferramentas exploratórias com caminhos absolutos específicos de máquina e dependência implícita de dados locais; `test_arvore.py` apresenta trecho aparentemente corrompido.
- `scripts/analyze_sast.py` cria diretório de saída ao importar/executar e analisa somente o módulo principal, apesar de mensagens/documentação de análise mais ampla.
- A documentação apresenta afirmações antigas de contagem de testes, OCR, cobertura e SAST que não correspondem necessariamente ao código atual.
- Foi observada configuração de senha PDF em texto claro; o valor não é repetido neste handoff nem nos artefatos.
- A web aceita processamento/uploads sem autenticação explícita observada e seu entrypoint usa host amplo por padrão; considerar apenas no contexto de exposição local/rede, sem inferir requisito novo.

## Handoff Summary
- **Achado relevante para a intenção**: o fluxo de notas já apresenta tabela e botão “Copiar para Google Sheets”. O backend de `src/webapp.py` produz texto tabulado do conjunto integral; o preview da tabela limita a exibição a 400 linhas. Assim, a melhoria pedida deve distinguir claramente os dados visíveis do preview dos dados copiados. A resposta/API já tem cobertura de tabulações e payload, mas a ação de clipboard no navegador não possui cobertura direta localizada.
- **Riscos / acompanhamento**: preservar a exportação/cópia integral ao evoluir a tabela; avaliar teste de interface para clipboard; tratar senha em configuração e exposição do servidor como achados de segurança contextuais; validar documentalmente divergências de OCR e qualidade antes de usar alegações antigas como evidência. Nenhum teste, build ou programa do projeto foi executado.
