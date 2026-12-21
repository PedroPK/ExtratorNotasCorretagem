# Pilha Tecnológica

## Linguagem e execução

- **Python**: aplicação, CLI, servidor web, scripts e testes. A documentação declara Python 3.8+; `pyproject.toml` configura Ruff/Black para Python 3.8. Não foi executado teste de compatibilidade de runtime.
- **Execução/empacotamento**: módulos são invocados diretamente; dependências instaladas por pip a partir de `resouces/requirements.txt`. Não foi identificado `setup.py`, `setup.cfg`, lockfile ou configuração de build de pacote.

## Web

- **FastAPI** (`>=0.115.0`) e **Uvicorn** (`>=0.30.0`) — endpoints e servidores para a aplicação principal e dashboard.
- **python-multipart** (`>=0.0.9`) — upload multipart.
- **httpx** (`>=0.27.0`) — cliente HTTP/testes.
- Frontend sem build separado: HTML, CSS e JavaScript ficam embutidos em `src/webapp.py`; não foi encontrado framework frontend.
- **Playwright** é importado pelo E2E, mas não consta nos requisitos examinados.

## Extração e dados

- **pdfplumber** (`>=0.10.3`) — texto, páginas e tabelas de PDFs.
- **pandas** (`>=2.0.0`) — DataFrames e transformação/exportação.
- **openpyxl** (`>=3.0.0`) — suporte a XLSX.
- **tqdm** (`>=4.65.0`) — progresso de execução.
- **Pillow** (`>=10.0.0`), **rapidocr** (`>=3.0.0`) e **onnxruntime** (`>=1.17.0`) — imagem e OCR de extrato.
- **requests** (`>=2.25.1`) — consultas HTTP auxiliares do mapeador.

## Qualidade e testes

- **pytest** (`>=7.0.0`) e **pytest-cov** (`>=4.0.0`).
- **Ruff**: regras de estilo/import/nome/bugs configuradas em `pyproject.toml`; exclui `validations` e `scripts`.
- **Black**: line length 100 e alvo py38.
- **mypy**: modo strict configurado com exceções para funções sem tipos e imports ausentes.
- **Bandit**: descrito no material SAST e chamado pelo script; configuração e saída histórica não foram atualizadas/verificadas nesta execução.
- **`.bandit`**: configuração de checks/exclusões para a análise Bandit.

## Infraestrutura e dados

- Sem banco de dados, containers, manifests de deploy, fila distribuída ou IaC identificados como runtime atual.
- Filesystem local para configuração, entradas, logs, saídas, métricas e partes de jobs.
- A arquitetura Redis/Kubernetes é conteúdo de planejamento em `docs/ARQUITETURA_ORQUESTRACAO.md`, não stack executada pelo código lido.

## Gestão de versões

`resouces/requirements.txt` declara limites inferiores sem pins; não há lockfile identificado. Portanto, as versões efetivamente instaladas não são determinadas por este repositório.
