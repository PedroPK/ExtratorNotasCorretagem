# Avaliação de qualidade

Escala: good / fair / poor. Esta etapa só leu o código; testes, builds e SAST não foram executados.

## Indicadores

| Critério | Nota | Evidência |
| --- | --- | --- |
| Clareza de nomes | good | Funções como `deduplicar_operacoes_sobrepostas`, `montar_tarefas` |
| Tamanho de função | fair | Várias funções longas em `processar_pdf` e handlers web |
| Tratamento de erro | fair | PDF com senha e página com falha seguem o lote; há `except:` nu e `except Exception` amplo. Em Rust, erros de OCR e de gravação de parciais são ignorados |
| Presença de testes | good | Python e Rust testam interrupção, sistema e jobs com leituras simuladas e E2E |
| Duplicação | fair | Helpers de número/data repetidos entre extrator e webapp; mapeamento em duas pastas `resouces`; página web em duas cópias |
| Código morto | fair | `limpar_ticker` e `tqdm` pouco alinhados ao fluxo atual; scripts em `validations/` fora do pytest |

## Testes

### Python

- Framework: pytest; marcadores `unit`, `integration`, `slow`, `formatting`, `extraction`, `mapping`, `sorting`, `e2e`.
- Cobertura: o CI exige 80% nas linhas alteradas (`diff-cover`); percentual não medido nesta varredura.
- E2E: Playwright com `WEBAPP_E2E_DEMO=1`, inclusive interrupção nas duas versões (`tests/e2e/test_interrupt_*.py`).
- `src/validations/` está excluído do Ruff e não entra em `testpaths`.
- Execução: `pytest tests/ -v` ou `scripts/run_tests.sh`.

### Rust

- `cargo test` em `rust/`, com `interrupt_extraction.rs`, `interrupt_web.rs`, `jobs.rs` e `system_routes.rs`.
- `node --test rust/tests/notes_tsv.test.js`: cópia tabulada da página.

### Interrupção, reinício e encerramento

Cobertos por `tests/test_processing_jobs.py`, `test_interrupt_*.py`, `test_image_jobs.py`, `test_system_*.py` e pelos testes Rust acima, com barreiras e leituras simuladas. Vários fixam o comportamento de esperar a leitura em andamento e o estado `cancelling`.

## Lint, tipos e segurança

- Ruff: regras E, W, F, I, N, UP, B; exclui `validations` e `scripts`.
- Black: linha 100.
- mypy: `strict = true`, mas `allow_untyped_defs = true`; `docs/SAST_RESULTS.md` registra timeout em análise completa.
- Bandit: config em `.bandit`.
- Rust: nenhuma configuração própria de rustfmt ou clippy.
- Relatórios SAST no repositório são antigos (v1.2.0 / 2024) frente ao CHANGELOG 1.8.0 e não cobrem Rust.

## CI/CD

`.github/workflows/testes.yml` roda pytest, `cargo test`, `node --test`, cobertura das linhas alteradas e `scripts/check_quality.py` em Ubuntu 24.04, Windows e macOS (Intel e ARM).

## Documentação

README e QUICKSTART cobrem instalação e uso das duas versões e descrevem que a interrupção espera o arquivo em leitura. Há guias de ano, testes, SAST, PDFs e orquestração. Problemas:

- totais de testes desatualizados;
- `logs.folder` duplicado em `resouces/application.properties`;
- README descreve a orquestração como desligada de início, mas a configuração distribuída a liga;
- `docs/ARQUITETURA_ORQUESTRACAO.md` ainda descreve como atual parte do estado anterior à orquestração;
- os prints do dashboard e alguns da web (`webapp_download.png`, `webapp_notes_sheets.png`, `webapp_preview_download.png`) não têm gerador nos testes E2E.

## Débito técnico

### Interrupção e ciclo de vida

- A parada só vale entre arquivos; um PDF longo ou uma imagem seguram o job sem prazo.
- `except:` nu e `except Exception` amplos no caminho de leitura engoliriam uma exceção de parada comum.
- Importar o extrator cria um arquivo de log e registra o handler de SIGINT (`src/extratorNotasCorretagem.py:35-63`).
- Jobs só em memória: reinício perde o estado, e os registros nunca são limpos.
- `_find_latest_export` pode devolver um arquivo anterior se o snapshot não achar o novo.
- Médias do dashboard: parada não grava estatística.

### Segurança

- Segredo `pdf.password` no repositório.
- Bind padrão da web em todas as interfaces (`0.0.0.0`), sem autenticação: interromper, reiniciar e encerrar ficam acessíveis na rede local.

### Outros

- Monólitos `webapp.py` e `extratorNotasCorretagem.py`.
- UI acoplada ao processo Python e duplicada na versão Rust.
- Indentação irregular em trechos de `webapp.py`.
- Abertura do navegador Rust no Mac chama `xdg-open`, comando do Linux (`rust/src/web.rs:88-91`).
- Plano Redis/K8s documentado e ainda não código.
- Parciais de jobs concluídos se acumulam nas duas versões.
- Itens abertos em `docs/ToDos.txt`.

## Paridade entre as versões

A suíte pytest e os JSON de estatísticas são o contrato de comportamento e de métricas da versão Python. A versão Rust mantém rotas, página, nomes de saída e deduplicação, mas extrai só por texto, sem leitura de tabelas. Este levantamento não comparou os resultados das duas versões com PDFs reais.
