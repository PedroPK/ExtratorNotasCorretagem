# Inventário de Componentes

## Extrator de notas e exportação

- **Localização**: `src/extratorNotasCorretagem.py`.
- **Responsabilidade**: processamento CLI e núcleo de domínio; lê PDFs/ZIPs, extrai tabelas/texto, trata valores/datas, resolve tickers, ordena e deduplica, filtra e exporta CSV/XLSX/JSON.
- **Dependências internas**: `config.py`, dados de mapeamento em `resouces/`, bibliotecas PDF/DataFrame/Excel e, opcionalmente, `feature_flags.py`/`orchestration.py`.
- **Consumidores**: CLI e `webapp.py`; testes em `tests/test_extrator_main.py`, `tests/test_data_sorting.py` e `tests/test_export_formats.py`.

## Interface web: notas e dividendos

- **Localização**: `src/webapp.py`.
- **Responsabilidade**: HTML/CSS/JavaScript embutidos, formulários, upload, jobs, progresso, preview, download, TSV para clipboard e OCR/parser de imagens de dividendos.
- **Dependências internas**: núcleo, configuração, orquestração, `Pillow`, OCR e utilitários Python.
- **Consumidores**: navegador local; contratos e rotas em `api-documentation.md`; testes em `tests/test_webapp.py` e `tests/e2e/`.

## Orquestração sequencial e paralela local

- **Localização**: `src/feature_flags.py`, `src/orchestration.py` e integração com `src/extratorNotasCorretagem.py`.
- **Responsabilidade**: escolher execução e controlar workers locais por PDF, estados/progresso, arquivos parciais e reducer com ordem estável e reconciliação.
- **Dependências internas**: núcleo, configuração e métricas.
- **Limite**: Redis, fila e cluster aparecem em desenho futuro, não como dependências do caminho observado.

## Configuração e mapeamentos de ativos

- **Localização**: `src/config.py`, `src/gerar_ticker_mapping.py`, `resouces/application.properties` e `resouces/tickerMapping*.properties`.
- **Responsabilidade**: resolução de caminhos/opções, senha PDF, logging e regras para converter descrições em tickers, opções e itens não mapeados.
- **Dependências**: `requests` e arquivos locais; o gerador possui integração externa opcional.
- **Consumidores**: extração, web e scripts de validação.

## Dashboard e estatísticas de execução

- **Localização**: `src/execution_stats.py` e `src/stats_webapp.py`.
- **Responsabilidade**: gravar/agregar histórico JSON de execução e servi-lo em painel web com totais, duração, modo e trabalhadores.
- **Dependências internas**: filesystem de estatísticas e módulo principal para gravação.

## Coleta e higienização de descrições de ativos

- **Localização**: `src/collect_asset_descriptions.py`, `src/sanitize_tickers.py` e `src/review_unmapped_mappings.py`.
- **Responsabilidade**: normalizar descrições, extrair descrições de documentos e revisar, validar ou corrigir arquivos de mapeamento.
- **Consumidores**: tarefas administrativas e manutenção de dados; não fazem parte do caminho padrão de cada requisição web.

## Ferramentas de validação e SAST

- **Localização**: `src/validations/` e `scripts/`.
- **Responsabilidade**: depuração pontual de PDF, verificação de mapeamentos/exportações e execução de utilitários de análise estática.
- **Dependências**: dados locais e bibliotecas externas; alguns scripts fazem operações de escrita quando executados, por isso não foram executados nesta análise.
- **Observação**: não tratadas como componente de runtime da aplicação.

## Testes automatizados

- **Localização**: `tests/`, `tests/e2e/`, `pytest.ini` e fixtures `tests/conftest.py`.
- **Responsabilidade**: cobrir unidades do núcleo, endpoints, OCR, serialização tabulada, orquestração e interações E2E.
- **Dependências**: pytest, `TestClient`, Playwright e bibliotecas da aplicação. Nenhum teste foi executado.

## Configuração, documentação e recursos do projeto

- **Localização**: `pyproject.toml`, `resouces/requirements.txt`, `.gitignore`, `README.md`, `CHANGELOG.md` e `docs/`.
- **Responsabilidade**: definir ferramentas, dependências, opções locais, guias de execução e explicações de comportamento.
- **Observação**: há documentação histórica com fatos que não correspondem necessariamente ao código atual, listados em `code-quality-assessment.md`.
