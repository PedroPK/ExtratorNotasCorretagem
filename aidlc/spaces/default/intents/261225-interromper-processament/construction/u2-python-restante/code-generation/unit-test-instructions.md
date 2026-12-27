# Instruções de teste da U2

## Preparação

pytest, com a configuração de `pytest.ini`. O ambiente `src/.venv` já foi preparado na U1. Em um computador novo, a partir da raiz:

```bash
src/.venv/bin/python -m pip install -r resouces/requirements.txt diff-cover pytest-timeout playwright
src/.venv/bin/python -m playwright install chromium
```

## Como rodar os testes desta parte

```bash
src/.venv/bin/python -m pytest tests/test_system_actions.py tests/test_image_jobs.py tests/test_system_routes.py tests/e2e/test_interrupt_dividends_e2e.py tests/test_processing_jobs.py tests/test_interrupt_webapp.py tests/e2e/test_interrupt_notes_e2e.py tests/test_webapp.py
```

Os arquivos da U1 entram porque cobrem o código que a U2 altera. Os testes de ponta a ponta usam a porta 8010, que precisa estar livre.

## Metas de cobertura

Pelo menos 80% das linhas do código novo ou alterado, conferido com a suíte inteira pelo comando de verificação aprovado.

## Simulações

Leitura de imagem simulada no lugar do OCR; barreiras e eventos para controlar a concorrência; reinício, encerramento e criação do processo auxiliar sempre simulados, para nenhum teste matar o próprio processo.

## Dados de teste

Arquivos temporários criados pelos próprios testes (`tmp_path`) e imagens geradas em memória. Nenhum PDF real nem senha.
