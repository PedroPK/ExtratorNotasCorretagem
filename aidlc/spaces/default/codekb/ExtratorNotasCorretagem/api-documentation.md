# Documentação de APIs

## Aplicação web

Serviço FastAPI em `src/webapp.py`. Upload usa `multipart/form-data`. Não há autenticação geral, middleware de autorização ou rate limiting encontrado. Shutdown/reboot são gates locais habilitados pelo entrypoint.

| Método e rota | Parâmetros | Resposta | Erros/efeitos |
|---|---|---|---|
| `GET /` | Nenhum | `200` HTML. | Abas notas/dividendos. |
| `POST /api/process-image` | `file` obrigatório; `payment_date` opcional (`DD/MM/AAAA`). | `200` JSON de dividendos com Data, Ticker, Tipo, Quantidade, Valor Recebido e TSV. | `400` não imagem/imagem inválida; `500` falha OCR; demo por variável E2E. |
| `POST /api/process` | `files`; `year`, `ticker`, `sort_by=name`, `output_format`, `orchestration` opcionais. | `200` preview, all_rows, colunas, totais, filename/download URL, formato e TSV. | `400` sem arquivo; `500` falha/processamento. Remove temporário ao fim. |
| `POST /api/process/start` | uploads e opções acima. | `{"job_id","total_files"}`. | `400` sem nota válida. Cria job e thread daemon. |
| `GET /api/process/input` | Nenhum | `{"folder","exists","total_files"}`. | Conta PDFs e ZIP do diretório configurado. |
| `POST /api/process/input/start` | filtros/opções acima. | `{"job_id","total_files"}`. | `404` pasta; `400` nenhum PDF. Fonte não removida. |
| `GET /api/process/status/{job_id}` | `job_id` path. | estado, mensagem, arquivo, workers, ativos, contagem, progresso, elapsed/ETA, result/error. | `404` job inexistente. |
| `POST /api/process/cancel/{job_id}` | `job_id` path. | altera para cancelling; terminal permanece terminal. | `404` job inexistente. |
| `GET /api/system/health` | Nenhum | status, boot_id, orchestration_enabled. | `200`; não autentica. |
| `POST /api/system/shutdown` | Nenhum | status shutting_down. | `403` não habilitado; agenda SIGTERM. |
| `POST /api/system/reboot` | Nenhum | status rebooting. | `403` não habilitado; `409` job ativo. |
| `GET /api/download/{filename}` | filename path. | FileResponse CSV/JSON/XLSX. | `400` nome inválido; `404` inexistente. |

### Payload de notas

`preview_rows`, `all_rows`, `columns`, `records_extracted`, `sheets_text`, `filename`, `download_url`, `export_format` e `preview_truncated`. Filtros por coluna são acumulativos. Página aceita 1–1000. Copiar filtrado considera todas as linhas filtradas; copiar todas ignora filtros/página. TSV escapa tabs, linhas e aspas.

Se Clipboard API falhar, a interface informa a permissão ou orienta baixar a planilha; não expõe o TSV inteiro.

## Dashboard

`src/stats_webapp.py`, loopback `127.0.0.1:8011`.

| Método e rota | Parâmetros | Resposta |
|---|---|---|
| `GET /` | Nenhum | HTML. |
| `GET /api/history` | `limit` 1–200, default 20 | resumo e execuções recentes com modo, workers, status, duração e totais. |

Lê `execucao_*.json` em `resouces/output/stats`.

## CLI

- extrator: `--year/-y`, `--ticker/-t`, `--sort-by/-s {name,mtime,ctime}`, `--orchestration/--no-orchestration`.
- webapp: `--host`, `--port=8000`, `--no-open-browser`, flags de orquestração.
- dashboard: `--host=127.0.0.1`, `--port=8011`, `--no-open-browser`.
- coletor: `--year/-y`, `--output/-o`.
- gerador: `--from-pdf`, `--year/-y`, `--output/-o`.
- sanitizador: `--fix`, `--report`.

## APIs externas

O gerador/sanitizador pode consultar fontes HTTP/web para tickers via `requests`. Não há contrato versionado ou autenticação identificada; disponibilidade depende da rede.
