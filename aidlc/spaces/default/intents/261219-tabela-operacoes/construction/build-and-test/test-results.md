# Resultado dos testes

## Compilação

- `python -m py_compile src\webapp.py`: sucesso.

## Testes

- Suíte não E2E: 394 passaram, 4 deselecionados, 0 falharam; `PYTHONUTF8=1` e `--basetemp` isolado.
- Testes web específicos: 26 passaram, com UTF-8 e diretório temporário isolado; estão incluídos nos 394 acima.
- Teste da tabela: 1 passou no Chromium via Playwright.
- Dois testes E2E existentes: 2 passaram no Chromium via Playwright.
- Teste E2E visual existente: 1 passou no Chromium via Playwright, com imagens e fixtures redirecionadas a diretório temporário para preservar as imagens do projeto.
- Total de casos distintos executados: 398 passaram, 0 falharam nas execuções finais.

## Diagnóstico de execução

A primeira execução da suíte não E2E resultou em 342 sucessos, 2 falhas de codificação e 50 erros por acesso negado ao diretório temporário padrão. A repetição com UTF-8 e diretório temporário isolado passou. Os testes específicos web também passaram nessa configuração.

Uma tentativa de teste visual isolado teve erro de sintaxe na invocação e outra teve erro de plugin pytest; a terceira execução passou. Não houve alteração nas imagens do projeto.

O projeto não definiu piso percentual de cobertura para esta alteração; cobertura percentual não foi medida.
