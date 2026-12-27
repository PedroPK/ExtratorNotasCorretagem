# Instruções de teste da U5

## Preparação

O `src/.venv` já preparado, com pytest e Playwright. Porta 8010 livre.

## Como rodar os testes desta parte

```bash
src/.venv/bin/python -m pytest tests
```

Roda a suíte Python inteira, porque a U5 mexe nos testes de ponta a ponta que geram as imagens. Eles regravam os arquivos de `docs/img/`.

## Metas de cobertura

Pelo menos 80% das linhas do código novo ou alterado em `src/`, conferidas pelo comando de verificação do projeto (`diff-cover`).

## Simulações

Modo demonstração (`WEBAPP_E2E_DEMO=1`); nenhum PDF real.

## Dados de teste

Arquivos de exemplo gerados pelos testes. Nenhuma senha: os testes só conferem que os scripts não têm senha escrita.
