# Avaliação de qualidade

Escala: good / fair / poor. Esta etapa só leu o código; testes e SAST não foram executados.

## Indicadores

| Critério | Nota | Evidência |
| --- | --- | --- |
| Clareza de nomes | good | Funções como `deduplicar_operacoes_sobrepostas`, `montar_tarefas` |
| Tamanho de função | fair | Várias funções longas em `processar_pdf` e handlers web |
| Tratamento de erro | fair | PDF com senha e página com falha seguem o lote; há `except:` nu e `except Exception` amplo |
| Presença de testes | good | 17 arquivos `test_*.py` mais 2 E2E; fixtures em `conftest.py` |
| Duplicação | fair | Helpers de número/data repetidos entre extrator e webapp; mapeamento em duas pastas `resouces` |
| Código morto | fair | `limpar_ticker` e `tqdm` pouco alinhados ao fluxo atual; scripts em `validations/` fora do pytest |

## Testes

- Framework: pytest; marcadores `unit`, `integration`, `slow`, `formatting`, `extraction`, `mapping`, `sorting`, `e2e`.
- Contagem de `def test_` nos arquivos (leitura estática): cerca de 394, incluindo parametrizações nomeadas como função. README/TESTING ainda falam em 82 testes — documentação atrasada.
- Cobertura: config presente; percentual não medido nesta etapa.
- E2E: Playwright na porta 8010, `WEBAPP_E2E_DEMO=1`, prints em `docs/img/`.
- `src/validations/` está excluído do Ruff e não entra em `testpaths`.

## Lint, tipos e segurança

- Ruff: regras E, W, F, I, N, UP, B; exclui `validations` e `scripts`.
- Black: linha 100.
- mypy: `strict = true`, mas `allow_untyped_defs = true`; `docs/SAST_RESULTS.md` registra timeout em análise completa.
- Bandit: config em `.bandit`.
- Relatórios SAST no repositório são antigos (v1.2.0 / 2024) frente ao CHANGELOG 1.7.5.

## CI/CD

Pasta `.github/` ausente. Não há pipeline versionado. Qualidade depende de execução local (`scripts/run_tests.sh`, `scripts/run_sast.sh`).

## Documentação

README e QUICKSTART cobrem instalação e uso. Há guias de ano, testes, SAST, PDFs e orquestração. Problemas: comando pip substituído por `ahh` no QUICKSTART; `analyze_sast.py` citado na raiz; totais de testes desatualizados; `logs.folder` duplicado na config de exemplo do README versus o arquivo real.

## Débito técnico

- Monólitos `webapp.py` e `extratorNotasCorretagem.py`.
- UI acoplada ao processo Python.
- Segredo `pdf.password` no repositório.
- Bind padrão da web em todas as interfaces (`0.0.0.0`).
- Jobs só em memória: reinício perde o estado.
- `_find_latest_export` pode devolver um arquivo anterior se o snapshot não achar o novo.
- Indentação irregular em trechos de `webapp.py`.
- Plano Redis/K8s documentado e ainda não código.
- Itens abertos em `docs/ToDos.txt`, inclusive a conversão Rust (24).

## Implicação para o porte

A suíte pytest e os JSON de estatísticas são o contrato de comportamento e de métricas. O porte deve manter as heurísticas de PDF e a deduplicação; a qualidade estrutural pode melhorar no Rust sem mudar o resultado da planilha.
