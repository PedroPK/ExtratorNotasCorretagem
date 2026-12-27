# Instruções de teste da U1

## Preparação

pytest, com a configuração de `pytest.ini`. Uma vez, a partir da raiz:

```bash
src/.venv/bin/python -m pip install -r resouces/requirements.txt diff-cover pytest-timeout playwright
src/.venv/bin/python -m playwright install chromium
```

## Como rodar os testes desta parte

```bash
src/.venv/bin/python -m pytest tests/test_processing_jobs.py tests/test_interrupt_extraction.py tests/test_interrupt_webapp.py tests/e2e/test_interrupt_notes_e2e.py tests/test_webapp.py tests/test_orchestration.py
```

`tests/test_webapp.py` e `tests/test_orchestration.py` entram porque cobrem o código alterado. Os testes de ponta a ponta usam a porta 8010, que precisa estar livre.

## Metas de cobertura

Pelo menos 80% das linhas do código novo ou alterado, conferido com a suíte inteira pelo comando de verificação aprovado.

## Simulações

Leitura simulada no lugar de `processar_pdf`; barreiras e eventos para controlar a concorrência; nada de esperas fixas para provar a parada.

## Dados de teste

Arquivos temporários criados pelos próprios testes (`tmp_path`). Nenhum PDF real nem senha.
