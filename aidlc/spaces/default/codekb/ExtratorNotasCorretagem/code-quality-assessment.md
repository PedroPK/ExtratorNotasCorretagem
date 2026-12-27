# Avaliação de qualidade

Escala: good / fair / poor. Esta etapa só leu o código; testes, builds e SAST não foram executados.

## Indicadores

| Critério | Nota | Evidência |
| --- | --- | --- |
| Clareza de nomes | good | Funções como `deduplicar_operacoes_sobrepostas`, `montar_tarefas` |
| Tamanho de função | fair | Várias funções longas em `processar_pdf` e handlers web |
| Tratamento de erro | fair | PDF com senha e página com falha seguem o lote; há `except:` nu e `except Exception` amplo. Em Rust, erros de OCR e de gravação de parciais são ignorados |
| Presença de testes | fair | Python tem 16 arquivos `test_*.py` mais 2 E2E; Rust tem poucos testes e a interrupção não é testada em nenhuma versão |
| Duplicação | fair | Helpers de número/data repetidos entre extrator e webapp; mapeamento em duas pastas `resouces`; página web em duas cópias |
| Código morto | fair | `limpar_ticker` e `tqdm` pouco alinhados ao fluxo atual; scripts em `validations/` fora do pytest; campo `cancel_flag` sem uso em Rust |

## Testes

### Python

- Framework: pytest; marcadores `unit`, `integration`, `slow`, `formatting`, `extraction`, `mapping`, `sorting`, `e2e`.
- Contagem de `def test_` nos arquivos (leitura estática): 395. README/TESTING ainda falam em 82 testes — documentação atrasada.
- Cobertura: config presente; percentual não medido nesta etapa.
- E2E: Playwright, `WEBAPP_E2E_DEMO=1`, ignorado quando `CI` está definido. `test_webapp_e2e.py` usa a porta 8010 e grava nove prints `webapp_*.png` em `docs/img/`; `test_notes_table.py` usa uma porta livre.
- `src/validations/` está excluído do Ruff e não entra em `testpaths`.
- Execução: `pytest tests/ -v` ou `scripts/run_tests.sh`.

### Rust

- `cargo test` em `rust/`: 18 funções de teste, 16 em `rust/tests/` e 2 em `rust/src/web.rs`.
- `node --test rust/tests/notes_tsv.test.js`: cópia tabulada da página.
- Não há E2E nem prints gerados a partir da versão Rust.

### Interrupção, reinício e encerramento

| Cenário | Python | Rust |
| --- | --- | --- |
| Rota de cancelamento | Só confere o estado gravado (`tests/test_webapp.py:380-449`) | Sem teste |
| Parada real do processamento | Sem teste | Sem teste |
| Arquivos após o cancelamento | Sem teste | Sem teste |
| Reinício: 403 e 409 | Testado (116-188) | Sem teste |
| Reinício real | Sem teste; a abertura da nova instância é simulada | Sem teste |
| Encerramento: 403 | Testado (92) | Testado (`rust/tests/api_pages.rs:39-43`) |
| Encerramento com job ativo | Sem teste | Sem teste |
| Recarga da página e uso das duas abas | Sem teste | Sem teste |

`tests/test_orchestration.py` controla a concorrência com barreiras, eventos e um `processar_pdf` falso, o que dispensa PDFs reais. O modo demo da web ignora o pedido de cancelamento (`src/webapp.py:2258-2268`).

## Lint, tipos e segurança

- Ruff: regras E, W, F, I, N, UP, B; exclui `validations` e `scripts`.
- Black: linha 100.
- mypy: `strict = true`, mas `allow_untyped_defs = true`; `docs/SAST_RESULTS.md` registra timeout em análise completa.
- Bandit: config em `.bandit`.
- Rust: nenhuma configuração própria de rustfmt ou clippy.
- Relatórios SAST no repositório são antigos (v1.2.0 / 2024) frente ao CHANGELOG 1.8.0 e não cobrem Rust.

## CI/CD

`.github/` existe, mas só com arquivos do AI-DLC; não há workflows. Não há pipeline versionado. Qualidade depende de execução local (`scripts/run_tests.sh`, `scripts/run_sast.sh`, `cargo test`).

## Documentação

README e QUICKSTART cobrem instalação e uso das duas versões, e admitem que o cancelamento e o reinício Rust ainda não funcionam. Há guias de ano, testes, SAST, PDFs e orquestração. Problemas:

- totais de testes desatualizados;
- `logs.folder` duplicado em `resouces/application.properties`;
- README descreve a orquestração como desligada de início, mas a configuração distribuída a liga;
- `docs/ARQUITETURA_ORQUESTRACAO.md` ainda descreve como atual parte do estado anterior à orquestração;
- os prints do dashboard e alguns da web (`webapp_download.png`, `webapp_notes_sheets.png`, `webapp_preview_download.png`) não têm gerador nos testes E2E.

## Débito técnico

### Interrupção e ciclo de vida

O comportamento está em `architecture.md`; aqui ficam os defeitos.

- **Cancelamento Rust sem efeito**: a bandeira criada em `rust/src/web.rs:317` não é ligada em nenhum ponto.
- **Cancelamento Python paralelo tardio**: nenhuma verificação dentro dos workers (`src/orchestration.py:258-264`).
- **Cancelamento grava planilha** com o que foi lido (`src/webapp.py:2289-2313`).
- **Estatística errada**: um cancelamento sequencial pela web é gravado como `completed` (`src/extratorNotasCorretagem.py:1392-1395`).
- **Médias do dashboard** incluem execuções canceladas, e o resumo soma canceladas e com falha no mesmo número.
- **Reinício Python vigia a porta errada** sem `--port`: 8000 (`src/webapp.py:120-130`) em vez de 8010 (2810).
- **Reinício Rust não implementado** (`rust/src/web.rs:118-129`).
- **Encerramento sem verificação de job** no servidor, nas duas versões.
- **Reexecução oculta**: um `TypeError` na extração refaz tudo sem a verificação de parada (`src/webapp.py:2225-2231`).
- **Jobs só em memória**: reinício perde o estado, e os registros nunca são limpos.
- `_find_latest_export` pode devolver um arquivo anterior se o snapshot não achar o novo, ou o arquivo de outro job simultâneo.
- **Inferência**: um `panic` na thread de um job Rust o deixaria `running` para sempre, bloqueando o reinício.

### Segurança

- Segredo `pdf.password` no repositório.
- Bind padrão da web em todas as interfaces (`0.0.0.0`), sem autenticação: cancelar, reiniciar e encerrar ficam acessíveis na rede local.
- Upload Rust usa o nome enviado sem limpeza ao montar o caminho (`rust/src/web.rs:196-200`): possível gravação fora da pasta temporária. A versão Python usa só o nome base.

### Outros

- Monólitos `webapp.py` e `extratorNotasCorretagem.py`.
- UI acoplada ao processo Python e duplicada na versão Rust.
- Indentação irregular em trechos de `webapp.py`.
- Upload Rust deixa pastas temporárias (`rust/src/web.rs:184`); parciais de job se acumulam nas duas versões.
- OCR Rust bloqueia uma thread do servidor (`rust/src/web.rs:164`).
- Dividendos em Rust são ordenados por texto de data, não por cronologia (`rust/src/dividends.rs:141`).
- Abertura do navegador Rust no Mac chama `xdg-open`, comando do Linux (`rust/src/web.rs:88-91`).
- **Inferência**: o limite padrão de corpo do axum (2 MB) não foi alterado e pode recusar uploads maiores.
- Plano Redis/K8s documentado e ainda não código.
- Itens abertos em `docs/ToDos.txt`.

## Paridade entre as versões

A suíte pytest e os JSON de estatísticas são o contrato de comportamento e de métricas da versão Python. A versão Rust mantém rotas, página, nomes de saída e deduplicação, mas extrai só por texto, sem leitura de tabelas. Este levantamento não comparou os resultados das duas versões com PDFs reais.
