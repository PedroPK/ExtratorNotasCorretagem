# Estrutura do Código

## Organização

Projeto Python de módulos planos, sem pacote `src` organizado por subpacotes. A pasta `resouces/` (grafia usada pelo projeto) concentra configuração, dependências e mapeamentos. `tests/` contém os testes pytest; `src/validations/` mantém scripts auxiliares. `docs/` reúne guias e registros de decisões.

## Módulos de aplicação (`src/`)

| Arquivo | Classificação | Responsabilidade e relações |
|---|---|---|
| `extratorNotasCorretagem.py` | Serviço/CLI, domínio, utilitários | Núcleo: leitura PDF/ZIP, extração tabela/texto, normalização, ticker, ordenação, deduplicação e exportação; usado pelo webapp e orchestration. |
| `webapp.py` | Controller/handler e apresentação | FastAPI, HTML/CSS/JS embutidos, upload, jobs, preview/TSV, download e OCR de dividendos; usa o núcleo, configuração e orquestração. |
| `orchestration.py` | Serviço/orquestração | Distribuição de PDFs, parciais locais, reducer e callbacks; depende do núcleo e estatísticas. |
| `feature_flags.py` | Configuração/utilitário | Interpreta opções explícitas, ambiente e configuração para orquestração. |
| `config.py` | Configuração | Lê `resouces/application.properties`, resolve caminhos e carrega valores/mapeamentos. |
| `gerar_ticker_mapping.py` | Serviço/integração | Gera/carrega mapeamentos de descrições, opções e não mapeados; inclui heurísticas e chamadas externas. |
| `collect_asset_descriptions.py` | Utilitário | Extrai e normaliza descrições de ativos de PDFs/ZIPs. |
| `sanitize_tickers.py` | Utilitário/validador | Valida regras de ticker e oferece correções/relatórios. |
| `review_unmapped_mappings.py` | Utilitário/CLI | Revisão e importação de mapeamentos não resolvidos. |
| `execution_stats.py` | Serviço/utilitário | Persiste/agrega históricos de execução e payload para dashboard. |
| `stats_webapp.py` | Controller/apresentação | Dashboard FastAPI e HTML de histórico; consome `execution_stats.py`. |

## Ferramentas e testes auxiliares

- `src/validations/`: scripts de exploração/debug de PDFs, extração, configurações, mapeamentos, preços e logs; inclui scripts com dependências de diretórios de dados e caminhos específicos de máquina. Não integra o fluxo principal.
- `scripts/run_map_from_pdfs.py`: lê PDFs/ZIPs configurados e aciona geração de mapeamento.
- `scripts/analyze_sast.py`: subprocessos para Ruff, Black, mypy e Bandit, com relatório pretendido em `resouces/sast_reports/`; trata só o módulo principal como alvo.
- `scripts/run_sast.sh`: script Bash de análise estática que percorre `src/` e gera relatórios; inclui escrita de HTML e relatórios ao ser executado.
- `scripts/run_tests.sh`: script Bash de pytest com cobertura; tenta instalar pytest/pytest-cov se pytest estiver ausente.
- `scripts/setup_and_generate.sh`: cria ambiente virtual, instala requisitos e chama o gerador de tickers; não executado.
- `tests/`: fixtures comuns, testes de extração, mapeamento, exportação, estatísticas, endpoints, OCR e orquestração.
- `tests/e2e/test_webapp_e2e.py`: testes Playwright que sobem a web local e capturam imagens; o módulo cria pastas de screenshot/fixtures no import, segundo o código lido.

## Configuração e documentação

- `resouces/requirements.txt`: dependências externas; sem lockfile.
- `resouces/application.properties`: valores operacionais, caminho de entrada/saída, logging e senha PDF; há um segredo em texto claro e seu valor foi omitido.
- `resouces/tickerMapping*.properties` e `src/resouces/tickerMapping*.properties`: dados de mapeamento carregados pelo código; os valores foram tratados como dados, não lidos linha a linha. `resouces/all_descriptions_clean.txt` é dado derivado.
- `pyproject.toml`: Ruff, Black, mypy e pytest; `pytest.ini`: descoberta, marcadores, timeout e cobertura.
- `.bandit`: seleção de testes Bandit e caminhos excluídos.
- `README.md`, `CHANGELOG.md`, `docs/`, `tests/README.md` e `src/validations/README.md`: documentação operacional e técnica.

## Padrões e relações

- Interfaces HTTP são definidas com decorators FastAPI e executam lógica no mesmo módulo ou encaminham ao núcleo.
- O DataFrame é o formato de trabalho principal para operações e exportação.
- A configuração é acessada por um gerenciador; módulos também importam funções globais/configuração e alguns scripts alteram `sys.path`, resultando em acoplamento ao layout local.
- A orquestração usa arquivos de parciais e índice para reduzir a dependência da ordem de conclusão dos workers.
- Não foram encontrados modelos de banco, migrações, camadas DAO ou persistência relacional.

## Questões observadas

- O núcleo e o webapp são arquivos extensos com responsabilidades de domínio, integração e apresentação juntas.
- Scripts em `src/validations/` são historicamente heterogêneos e alguns contêm caminhos absolutos locais; há arquivo com trecho aparentemente corrompido (`test_arvore.py`).
- O conteúdo legado de testes e documentação possui expectativas simplificadas/duplicadas; os testes não foram executados nesta varredura.
