## Developer Code Scan Results

Varredura focada para a intenção `261227-interrupcao-imediata`, sobre o commit `86589db137dff0358ba8a18746e1c1a04ddc32f8`. Só leitura de código: nada foi executado. Afirmações marcadas como **inferência** não foram confirmadas em execução.

### Scan Coverage
- **Analyzed deeply**:
  - `src/webapp.py` (jobs, rotas, OCR, sistema; na página, só os trechos de interrupção)
  - `src/orchestration.py`
  - `src/extratorNotasCorretagem.py` (leitura, laço sequencial, exportação, estatísticas, sinal de parada)
  - `rust/src/jobs.rs`
  - `rust/src/pipeline.rs`
  - `rust/src/orchestration.rs`
  - `rust/src/web.rs`
  - `rust/src/ocr.rs`
  - `rust/src/pdf.rs`
  - `rust/src/extract.rs`
  - `rust/src/export.rs`
  - `rust/src/pages.rs`
  - `rust/src/bin/webapp.rs`
  - `rust/assets/notes.html` (trechos de interrupção e consulta)
- **Skimmed only**:
  - `src/processing_jobs.py` (lido por inteiro, mas fora dos caminhos do snapshot; ver o handoff)
  - `tests/test_webapp.py`, `tests/test_orchestration.py`, `tests/e2e/`, `rust/tests/` (trechos e busca de textos)
  - `tests/test_processing_jobs.py`, `tests/test_interrupt_extraction.py`, `tests/test_interrupt_webapp.py`, `tests/test_image_jobs.py`, `tests/test_system_actions.py`, `tests/test_system_routes.py`
  - `rust/src/listing.rs`, `rust/src/stats.rs`, `rust/src/ocr_assets.rs`, `README.md`, `docs/QUICKSTART.md`, `CHANGELOG.md`, `.github/workflows/testes.yml`
- **Left out**:
  - `rust/target/`, `.venv/`, `__pycache__/`, ativos de OCR

### Packages Found
- `src/` — aplicação (CLI, web, dashboard) — Python — extração e jobs web
- `rust/` — crate com biblioteca e binários — Rust — versão equivalente
- `rust/vendor/rapidocr-core` — biblioteca local (não lida) — Rust — OCR no Mac e no Linux

### Build System
- **Type**: pip (`resouces/requirements.txt`); Cargo
- **Config Files**: `pyproject.toml`, `pytest.ini`, `rust/Cargo.toml`
- **Build Dependencies**: `webapp.py` → `processing_jobs`, `extratorNotasCorretagem`, `orchestration`; `web.rs` → `jobs`, `pipeline`, `ocr`, `export`

### APIs Discovered
- HTTP — `src/webapp.py` e `rust/src/web.rs` — interrupção por `POST /api/process/cancel/{job_id}` (`webapp.py:3477`, `web.rs:1078`); sistema por `POST /api/system/{reboot,shutdown}`

#### 1. Modelo de execução por job (um job ativo por vez, `processing_jobs.py`, `jobs.rs`)

| Caso | Python | Rust |
| --- | --- | --- |
| Thread do job | `threading.Thread` daemon (`webapp.py` rotas `/start`, a partir de ~3238 e ~3342); rotas antigas usam `run_in_threadpool` | `std::thread` "job" (`web.rs:497`) |
| Notas, sequencial | Lê na própria thread do job (`extratorNotasCorretagem.py:1320-1400`) | Idem (`pipeline.rs:114`) |
| Notas, paralelo ("orquestração") | `ThreadPoolExecutor` (`orchestration.py:268`), no máximo `worker_count` entregues por vez (`272-285`); a thread do job espera em `wait(FIRST_COMPLETED)` (`287`) | N `std::thread` sobre fila em memória, com `join` (`orchestration.rs:120-214`) |
| Dividendos (OCR) | Na thread do job; `engine(...)` do RapidOCR é uma chamada única (`webapp.py:482`); motor global `_OCR_ENGINE` | Na thread do job (`web.rs:1001`); Mac/Linux: `run_image` sob o `Mutex` global `ENGINE` (`ocr.rs:38-60`); Windows: `RecognizeAsync(..).get()` (`ocr.rs:131`) |
| Processos filhos para ler | Nenhum (só o auxiliar de reinício, `webapp.py:162`) | Nenhum |

#### 2. Onde o sinal é consultado e o que bloqueia entre consultas

Fluxo atual: a rota liga `cancel_requested` e o status vira `cancelling`; só a thread do job leva a `cancelled`, depois de a leitura voltar e de apagar as pastas (`webapp.py:3006-3092`; `web.rs:533-635`).

| Ponto de consulta | Python | Rust |
| --- | --- | --- |
| Antes de começar a ler | `mark_running` (`webapp.py:3018`) | `web.rs:546` |
| Antes de cada arquivo | `extratorNotasCorretagem.py:1321-1332` | `pipeline.rs:141-146` |
| Paralelo, antes de entregar | `orchestration.py:157`, `274-285` | `orchestration.rs:128-133` |
| Ponto sem volta (`begin_commit`) | antes da estatística, do filtro/planilha e da conclusão | `pipeline.rs:207`, `web.rs:540-600`, `637+` |
| Demonstração | `_hold_demo_file` (`webapp.py:3095`) | `hold_demo` (`web.rs:751`) |

Entre consultas não há verificação alguma:
- Python: `processar_pdf` (`extratorNotasCorretagem.py:775`): `pdfplumber.open` e, por página (`836`), `extract_text` (`841`) e `extract_tables` (`848`). Entrada de ZIP é lida inteira antes. OCR é uma chamada só, mais a carga do motor na primeira vez.
- Rust: `extract_text_from_mem_by_pages` extrai **todas as páginas numa chamada** (`pdf.rs:19`); o laço por página de `extract.rs:125` vem depois e só aplica regex. OCR é uma chamada só.
- Gravação da planilha: depois do ponto sem volta; o pedido é recusado (`accepted: false`, fase `writing`).

#### 3. O que é escrito durante a leitura (o que sobraria se o trabalho fosse morto no meio)

| Saída | Quando | Se morto no meio |
| --- | --- | --- |
| Pasta temporária do envio (`extrator_web_job_*`, `webapp.py:3288`; `extrator_web_<uuid>`, `web.rs:349`) | Antes da leitura | Sobra. Quem apaga é o próprio job; em Rust o `Drop` não roda com `exit`/`exec` |
| Parciais `jobs/{job_id}/parts/NNNN.json` (só paralelo) | Ao fim de cada arquivo | Sobram. Python grava atômico pela thread do job (`orchestration.py:55-63`, pode sobrar `.tmp`); Rust usa `fs::write` no worker (`orchestration.rs`, não atômico) |
| `reduce.lock` | Depois de ler tudo | Sobra na pasta do job |
| Log `extracao_*.log` | Contínuo | Fica (esperado) |
| Estatística `execucao_*.json` | Depois do ponto sem volta | Não é escrita em parada |
| Planilha `dados_extraidos_*` | Depois do ponto sem volta | Não é escrita em parada; matar o processo durante a gravação poderia truncá-la (**inferência**) |
| Estado dos jobs | Só memória | Perdido com o processo |

`processar_pdf` e o OCR não escrevem arquivos próprios além do log. A pasta de entrada é só lida e nunca pode ser apagada.

#### 4. Meios técnicos para parar no meio (sem decidir)

**A. Abandonar a leitura (parada lógica):** marcar `cancelled` na hora e deixar a thread terminar sozinha, descartando o resultado.
- A favor: mudança pequena; igual nos três sistemas; o ponto sem volta já impede planilha e estatística; `update_progress` e `finish` já ignoram job final.
- Contra: CPU e memória seguem em uso; um novo job pode começar e disputar com o antigo ("um job por vez" deixa de valer para a CPU); a tela diria "Interrompido" com trabalho ainda rodando.
- Limpeza: apagar o envio enquanto é lido pode falhar no Windows (**inferência**) e gerar "Não foi possível apagar". No Python paralelo, `_gravar_parcial` recria `jobs/{job_id}/parts` depois da limpeza (`orchestration.py:58`); a limpeza teria de ocorrer (ou se repetir) quando a thread acabar.
- OCR: Rust Mac/Linux mantém o `Mutex ENGINE`, e a imagem seguinte espera a abandonada. Python compartilha `_OCR_ENGINE` entre threads (uso concorrente não verificado).
- Encerrar/Reiniciar: em Rust, `exit`/`exec` matam as threads na hora (limpar antes). Em Python, as threads do `ThreadPoolExecutor` são aguardadas na saída do interpretador, o uvicorn pode esperar requisição aberta (rotas antigas) e o efeito do `SIGTERM` difere por sistema (**inferência**). O auxiliar de reinício espera a porta por cerca de 10 s (`webapp.py:104-108`).

**B. Verificação cooperativa mais fina:**
- Python: entre páginas e entre `extract_text` e `extract_tables`. A espera passa a ser de uma página, não zero. A exceção de parada não pode derivar de `Exception`, porque há `except Exception` no laço de páginas, em `processar_pdf`, no laço sequencial e em `_processar_tarefa`, e um `except:` nu (`extratorNotasCorretagem.py:824`).
- Rust: exige trocar a extração "todas as páginas de uma vez" por uma página a página (o caminho `extract_with_lopdf` já percorre por página, com qualidade de texto possivelmente diferente).
- OCR: não há ponto interno nas chamadas usadas. O ONNX Runtime e o WinRT têm meios próprios de cancelar, mas os wrappers usados (`rapidocr`, `rapidocr_core`) não foram verificados quanto a expô-los.

**C. Ler num processo filho que pode ser morto:**
- Para de fato o PDF e o OCR nos três sistemas (`terminate`/`kill`; no Windows é `TerminateProcess`, sem limpeza no filho). O pai faz a limpeza.
- Python: `spawn` no Windows e no Mac, `fork`/`forkserver` no Linux conforme a versão (`fork` com threads é frágil). O filho reimporta pandas, pdfplumber e o extrator, cujo import **cria um arquivo de log novo e registra o handler de SIGINT** (`extratorNotasCorretagem.py:35-63`). Progresso, métricas e resultado precisam de IPC; `should_stop` e callbacks não atravessam processos. O motor de OCR seria recarregado a cada job, salvo um filho persistente, reiniciado só quando morto. Testes que usam `monkeypatch` sobre `processar_pdf`/OCR não alcançam um filho `spawn`.
- Rust: `std::process::Command` com o próprio executável e um modo interno; precisa de protocolo de entrada/saída. Os leitores injetados (`FileReader`, `ImageReader`, closures) não atravessam processos. O binário de depuração lê imagem em cerca de 14 s, contra 4 s em release (`CHANGELOG.md`, 1.9.0); o custo de subir o filho e carregar o motor não foi medido.
- Variante: um filho por job (todo o trabalho) ou por arquivo (mais partidas).

**D. Matar a thread:** Rust não oferece meio seguro. Em Python, `PyThreadState_SetAsyncExc` (via `ctypes`) só age entre bytecodes, não interrompe código C (ONNX, imagem), pode ser engolido pelo `except:` nu e pode deixar travas presas.

Combinações possíveis: A na tela e B/C para liberar CPU; C só para o OCR e B para notas.

#### 5. Textos e testes que fixam "esperar o arquivo atual"

| Texto | Python | Rust |
| --- | --- | --- |
| "Aguarde. Terminando o arquivo em leitura..." (servidor) | `processing_jobs.py:23` | `jobs.rs:13` |
| Idem (página, `STOPPING_TEXT`) | `webapp.py:1974` | `rust/assets/notes.html:1462` |
| "...O arquivo em leitura termina antes de parar." (diálogo) | `webapp.py:1222`, `2644` | `notes.html:710`, `2132` |
| "A leitura da imagem termina antes de o resultado ser descartado." | `webapp.py:2643` | `notes.html:2131` |
| Estado "Interrompendo" / botão "Interrompendo..." | `webapp.py:2025`, `2078-2083`, `2338-2373` | `notes.html:1513`, `1566-1571`, `1826-1861` |
| Comentários e docstrings | `webapp.py:2985` | `web.rs:1000`; `jobs.rs` (`STOPPING_MESSAGE`) |
| Log CLI (Ctrl+C, fora dos três botões) | `extratorNotasCorretagem.py:55`, `1330` | — |

Documentação: `README.md:112-113`, `docs/QUICKSTART.md:256`, `CHANGELOG.md` (1.9.0); prints `docs/img/webapp_notes_interrupt_*.png`, `webapp_notes_interrupted.png`, `webapp_dividends_interrupt_button.png`.

Regras anteriores (intent `261225-interromper-processament`): FR2.1, FR2.2, a consequência em `requirements.md:95` e o "fora de escopo" `requirements.md:102`; AC1.1.3, AC1.2.1, AC2.1.2, AC2.2.2; BR2.1 e BR2.3 da U1, BR3.3 da U2, BR2.4 da U3; decisão em `domain-design/decisions.md:14`; contrato `contract-summary.md:138`.

Testes que dependem da espera ou do estado `cancelling`:
- `tests/test_interrupt_extraction.py:55-103` (nenhum arquivo novo; os em leitura terminam)
- `tests/test_interrupt_webapp.py:98+` e `tests/test_image_jobs.py:140-153`, `191+` (`cancelling` até liberar a leitura)
- `tests/test_processing_jobs.py:31-95` (máquina de estados)
- `tests/test_webapp.py:187-208` (reinício espera o job) e `407-446` (`cancelling` persiste)
- `rust/tests/interrupt_extraction.rs:132` (`parallel_stop_finishes_only_the_files_already_being_read`), `interrupt_web.rs:35-60`, `160-200`, `system_routes.rs:98-135`, `jobs.rs:41-145`
- `tests/e2e/test_interrupt_notes_e2e.py:101-118` e `test_interrupt_dividends_e2e.py:129-150` (esperam "Interrompendo..." e "A leitura da imagem termina"); `test_interrupt_rust_e2e.py:143-200`

### Frameworks & Libraries
- FastAPI/uvicorn — `>=0.115` / `>=0.30` — web Python
- pdfplumber — `>=0.10.3`; rapidocr — `>=3.0`; onnxruntime — `>=1.17` — leitura
- axum 0.8, tokio 1, pdf-extract 0.7, lopdf 0.34, rapidocr-core (local), windows 0.58 — Rust

### Test Coverage
- **Test Directories**: `tests/`, `tests/e2e/`, `rust/tests/`
- **Test Frameworks**: pytest, Playwright, cargo test, node --test
- **Coverage Config**: presente; o CI exige 80% nas linhas alteradas (`diff-cover`)

### Code Quality Indicators
- **Linting**: Black e Ruff; `cargo fmt` e `clippy`; `scripts/check_quality.py`
- **CI/CD**: `.github/workflows/testes.yml` (Ubuntu 24.04, Windows, macOS Intel e ARM)
- **Documentation**: README, QUICKSTART e CHANGELOG descrevem a espera

### Technical Debt Signals
- `except:` nu em `extratorNotasCorretagem.py:824`
- Import do extrator com efeitos colaterais (log, pastas, sinal) (`35-63`)
- Página duplicada em `webapp.py` e `rust/assets/notes.html`
- `extract.rs:100-102`: na falha, tenta reler o caminho dado só pelo nome do arquivo
- Parciais de jobs concluídos não são apagados

## Handoff Summary
- **Intent-relevant finding**: nenhuma das versões consegue parar no meio de um arquivo ou imagem. O sinal só é visto entre arquivos (`extratorNotasCorretagem.py:1321`, `orchestration.py:274`, `pipeline.rs:141`, `orchestration.rs:128`), e o job só vira `cancelled` quando a própria thread de leitura volta (`webapp.py:3006-3092`, `web.rs:533-635`). Em Rust, a extração de um PDF é uma chamada única (`pdf.rs:19`); o OCR é uma chamada única nas duas versões. "Imediato" exige abandonar a thread (a tela para, a CPU não) ou ler em processo filho (para de fato, com IPC e custo de partida).
- **Risks / follow-up**: definir se "imediato" significa tela liberada ou CPU liberada; a limpeza antes de `cancelled` (BR2.3) conflita com o abandono; Python paralelo recria a pasta de parciais; OCR Rust abandonado trava a imagem seguinte pelo `Mutex`; "um processamento por vez" precisa ser revisto no abandono; `src/processing_jobs.py` e os testes de interrupção ficaram fora dos caminhos do snapshot.
