## Developer Code Scan Results

Varredura focada na interrupção de processamento, feita só por leitura: nenhum teste, build ou programa foi executado. O que não foi confirmado no código está marcado como **inferência**. Linhas do commit `af7a2234f66191e7b0d91ad8b25b1b618c576997`.

A página Rust (`rust/assets/notes.html`) é igual à página Python, exceto por atributos `data-testid` e escapes de texto: linha em `notes.html` = linha em `src/webapp.py` menos 442.

### Scan Coverage

- **Analyzed deeply**: `src/webapp.py`, `src/orchestration.py`, `src/extratorNotasCorretagem.py`, `src/config.py`, `src/execution_stats.py`, `src/feature_flags.py`, `rust/Cargo.toml`, `rust/src/`, `rust/tests/`, `rust/assets/notes.html`, `tests/conftest.py`, `tests/test_webapp.py`, `tests/test_orchestration.py`, `tests/test_execution_stats.py`, `tests/test_implementation_field.py`, `tests/test_stats_webapp.py`, `tests/e2e/test_webapp_e2e.py`, `tests/e2e/test_notes_table.py`, `README.md`, `docs/ARQUITETURA_ORQUESTRACAO.md`
- **Skimmed only**: `rust/assets/dashboard.html`, `rust/Cargo.lock`, demais arquivos de `tests/`, `src/stats_webapp.py`, utilitários de mapeamento em `src/`, `src/validations/`, `src/resouces/`, `resouces/`, `scripts/`, `CHANGELOG.md`, demais guias de `docs/`, `docs/img/`, `pyproject.toml`, `pytest.ini`, `.bandit`
- **Left out**: `rust/target`, caches, ambientes virtuais, saídas ignoradas pelo Git, instalação do AI-DLC e os itens não versionados `migration/`, `MIGRATION.md` e `QUICK_START.md`

### Packages Found

- `src/` - scripts Python sem pacote instalável: extrator e CLI, orquestração, webapp, dashboard, configuração, utilitários de mapeamento
- `rust/` - crate `extrator_notas_corretagem` 0.1.0, com biblioteca e sete binários (`extrator`, `webapp`, `stats_webapp`, `collect_asset_descriptions`, `gerar_ticker_mapping`, `sanitize_tickers`, `review_unmapped_mappings`)
- `tests/` - pytest, com E2E Playwright em `tests/e2e/`
- `rust/tests/` - testes de integração Rust e um teste JavaScript

### Build System

- **Type**: pip com `requirements.txt` (Python); Cargo (Rust)
- **Config Files**: `resouces/requirements.txt`, `pyproject.toml`, `pytest.ini`, `.bandit`, `rust/Cargo.toml`, `rust/Cargo.lock`
- **Build Dependencies**: os scripts Python importam uns aos outros pelo `sys.path`; os binários Rust dependem da biblioteca do próprio crate; as duas versões leem e gravam em `resouces/`

### APIs Discovered

- As duas versões expõem as mesmas rotas HTTP. Processamento: `POST /api/process-image`, `/api/process`, `/api/process/start`, `/api/process/input/start`, `/api/process/cancel/{job_id}`; `GET /api/process/input`, `/api/process/status/{job_id}`. Sistema: `GET /api/system/health`, `POST /api/system/shutdown`, `POST /api/system/reboot`. Arquivos e página: `GET /api/download/{filename}`, `GET /`
- Dashboard nas duas versões: `GET /`, `GET /api/history`

### Frameworks & Libraries

- Python: FastAPI `>=0.115.0`, uvicorn `>=0.30.0`, pdfplumber `>=0.10.3`, pandas `>=2.0.0`, rapidocr `>=3.0.0`, onnxruntime `>=1.17.0`
- Rust (versões do `Cargo.lock`): axum 0.8.9, tokio 1.55.0, lopdf 0.34.0, pdf-extract 0.7.12, rust_xlsxwriter 0.79.4, `windows` 0.58.0 só no Windows

### Test Coverage

- **Test Directories**: `tests/`, `tests/e2e/`, `rust/tests/`, módulo de testes dentro de `rust/src/web.rs`
- **Test Frameworks**: pytest, Playwright, `cargo test`, `node --test`
- **Coverage Config**: pytest-cov sobre `src` em `pytest.ini`; nada configurado em Rust. Percentual não medido

### Code Quality Indicators

- **Linting**: Ruff, Black, mypy e Bandit para Python; nenhuma configuração própria de rustfmt ou clippy encontrada
- **CI/CD**: nenhum workflow. `.github/` só contém arquivos do AI-DLC
- **Documentation**: boa, com partes atrasadas (total de testes, estado da orquestração)

### Technical Debt Signals

- `src/webapp.py` (2848 linhas) e `src/extratorNotasCorretagem.py` (1710) concentram muitas responsabilidades
- A página existe em duas cópias que precisam mudar juntas
- Cancelamento Rust desligado do processamento: a bandeira nunca é ligada
- Porta padrão do reinício Python diferente da porta padrão do servidor
- Nome de upload Rust usado sem limpeza no caminho gravado
- Servidor sem autenticação e aberto em `0.0.0.0` por padrão

### Answers to the Intent Questions

#### 1. Ciclo de vida do processamento de notas

- **Python**
  - Início: `/api/process/start` (`src/webapp.py:2549-2599`) e `/api/process/input/start` (2616-2664) registram o job em `_PROCESS_JOBS`, em memória (50), com status `queued`, e abrem uma thread daemon que roda `_run_processing_job` (2333-2428).
  - Não há limite de jobs simultâneos e os registros nunca são removidos.
  - O modo paralelo usa `ThreadPoolExecutor` (`src/orchestration.py:256`): threads, sem processos filhos. A configuração distribuída o deixa ligado com 4 workers, então é o modo padrão.
  - Estados: `queued`, `running`, `cancelling`, `cancelled`, `completed`, `failed`. O progresso chega por `on_progress` (`src/webapp.py:2345-2380`) e a página consulta o status a cada 700 ms (1918-1936). Um erro vira `failed` (2418-2425).
- **Rust**
  - `spawn_job` (`rust/src/web.rs:315-379`) abre uma `std::thread`; o estado fica em um mapa em memória.
  - O modo paralelo abre N threads sobre uma fila (`rust/src/orchestration.rs:95-181`), consumida do fim para o começo (122).
  - O status devolve sempre `elapsed_seconds: 0` e `eta_seconds: null` (`rust/src/web.rs:494-495`).
- **As duas páginas**: nenhum botão chama a rota de cancelamento. A página só sabe exibir o estado `cancelled` se ele aparecer (`src/webapp.py:2122-2125`).

#### 2. O que um cancelamento interrompe de fato

- **Python**: a rota só liga `cancel_requested` e muda o status para `cancelling` (`src/webapp.py:2704-2733`).
  - **Sequencial**: a verificação ocorre uma vez por arquivo, antes de começá-lo (`src/extratorNotasCorretagem.py:1270-1282`). O PDF em leitura vai até o fim; não há verificação por página (laço em 834).
  - **Paralelo**: a verificação só existe no laço que envia as tarefas ao pool (`src/orchestration.py:258-264`), que termina quase de imediato. Depois disso o cancelamento **não interrompe nada**: todos os PDFs da fila são lidos, porque o worker não verifica e nenhum `Future` é cancelado.
  - **Resultado tardio**: depois de parar, `_build_processing_result` ainda exporta o que foi extraído (`src/webapp.py:2289-2313`) e o job guarda esse resultado como `cancelled` (2397-2405).
  - Se ocorrer um `TypeError` durante a extração, o código recomeça tudo sem a verificação de parada (2225-2231).
- **Rust**: o cancelamento **não tem efeito**. `cancel_job` (`rust/src/web.rs:501-514`) só altera o JSON do job; a `AtomicBool` criada na linha 317 não é guardada no estado e não há nenhum `.store(` em `rust/src`. As verificações por arquivo existem (`rust/src/pipeline.rs:60`, `rust/src/orchestration.rs:117`), mas nunca veem o pedido. O job lê tudo, exporta e termina como `completed` (362-365).
- **OCR de dividendos**: não há cancelamento em nenhuma versão (pergunta 5).

#### 3. Saídas e gravação

- **Python**
  - A planilha é gravada uma vez, no fim, direto no nome final `dados_extraidos{_TICKER}_{data}_{hora}.{ext}` (`src/extratorNotasCorretagem.py:1515-1604`). Um arquivo por segundo: os anteriores ficam, mas duas exportações no mesmo segundo se sobrescrevem.
  - As estatísticas `execucao_{id}.json` também são gravadas só no fim (171-175). No cancelamento paralelo ficam como `cancelled` (`src/orchestration.py:327-330`); no sequencial pela web ficam como `completed` (`src/extratorNotasCorretagem.py:1392-1395`), porque só olham o Ctrl+C.
  - Parciais: `resouces/output/jobs/{id}/parts/NNNN.json`, gravados de forma atômica (`src/orchestration.py:55-63`) e nunca apagados.
  - Os uploads temporários são removidos no `finally` (`src/webapp.py:2426-2428`).
- **Rust**
  - Mesmos nomes e mesma regra por segundo (`rust/src/export.rs:12-64`). Nenhuma gravação é atômica; o CSV é gravado, relido e regravado (66-82).
  - Parciais gravados com erro ignorado (`rust/src/orchestration.rs:163-164`). Pastas temporárias de upload nunca são removidas (`rust/src/web.rs:184`).
- **Inferência**: encerrar o processo durante a gravação pode deixar uma planilha ou estatística truncada. Os resultados anteriores não são tocados, pois têm outro nome.

#### 4. Reiniciar e encerrar

- **Python**
  - Encerrar (`src/webapp.py:2747-2758`) **não** recusa com job ativo: envia `SIGTERM` a si mesmo após 0,8 s (109-117).
  - Reiniciar (2761-2776) responde 409 se houver job `running` ou `cancelling` (61, 152-154). Não conta `queued`, leitura de imagem nem o `/api/process` síncrono. Sem job, abre um processo auxiliar que espera a porta liberar e sobe a nova instância (64-92, 140-161).
  - **Defeito existente**: sem `--port`, o auxiliar vigia a porta 8000 (120-130), mas o servidor usa a 8010 (2810).
- **Rust**
  - Encerrar (`rust/src/web.rs:107-116`) não verifica job e chama `std::process::exit(0)` após 400 ms.
  - Reiniciar (118-129) responde 409 com job ativo, incluindo `queued`. Sem job, só devolve um JSON: **nada é reiniciado**. A página espera 30 s e mostra que a nova instância não respondeu.
- **As duas páginas** bloqueiam os dois botões com "Ação bloqueada" enquanto há job (`src/webapp.py:1493`, 1512, 2041, 2058).
- Nenhuma versão tem processos filhos trabalhando nas notas; as threads morrem com o processo.
- **Inferência, por sistema**: no Windows, `os.kill` com `SIGTERM` encerra o Python na hora. No Mac e no Linux, o uvicorn faz um encerramento ordenado e pode esperar uma requisição em andamento, como o OCR. Em Rust a saída é imediata nos três sistemas.

#### 5. Aba de dividendos

- **Python**: `/api/process-image` (`src/webapp.py:2496-2510`) lê a imagem em uma thread do servidor e responde no fim. É uma única chamada ao RapidOCR (412), sem job, progresso ou ponto de parada. Funciona nos três sistemas. A página envia só a primeira imagem (1541) e não usa `AbortController` (1360-1371). Nada é gravado em disco.
- **Rust**: a leitura roda dentro do handler assíncrono (`rust/src/web.rs:138-171`), ocupando uma thread do servidor. Usa o OCR do Windows (`rust/src/ocr.rs:30-58`). No Mac e no Linux devolve texto vazio (24-28), portanto "conclui" com zero registros.
- **Inferência**: abandonar a requisição no navegador liberaria a tela, mas a leitura em curso continuaria no servidor.

#### 6. As duas abas ao mesmo tempo

- No servidor, notas e dividendos podem rodar juntos, e vários jobs de notas também.
- Na página, cada aba só desativa o próprio botão, mas as duas usam a mesma variável `activeJobId` (`src/webapp.py:1148`, 1551, 1578, 2116, 2136). A que terminar primeiro apaga a marca da outra. Depois disso, a aba de dividendos permite encerrar com um job de notas ainda ativo.
- O mesmo vale para Rust.

#### 7. Recarregar a página

- O job não é recuperado nas duas versões. O identificador só existe na memória da página (`src/webapp.py:1630`), não há armazenamento local nem rota que liste jobs, e a inicialização não procura nenhum (2145-2148).
- O job continua no servidor. O usuário pode iniciar outro em paralelo.

#### 8. Tabela com o resultado anterior

- **Notas**: apagada a cada novo envio (`src/webapp.py:2099`) e em "Limpar" (1989), por `notesClearResults` (1881-1900): linhas, colunas, filtros, página, link de download e métricas.
- **Dividendos**: apagada no envio (1547) e em "Limpar" (1481).
- Os dados das notas estão em variáveis da página, no `result` do job em memória no servidor e na planilha em disco. Seria tecnicamente possível exibi-los de novo; nenhum código faz isso. Os de dividendos só existem na página.
- Depois de recarregar ou reiniciar, resta só a planilha.

#### 9. Testes e capturas

- **Python**: os testes de cancelamento só mudam um dicionário e conferem a resposta (`tests/test_webapp.py:380-449`). Reinício: 403, 409 e chamada simulada (116-188). Encerramento: só 403 (92).
- **Rust**: só encerramento 403 (`rust/tests/api_pages.rs:39-43`). Nada sobre cancelar ou reiniciar.
- **Lacunas nas duas versões**: parada real, arquivos após o cancelamento, encerramento com job ativo, reinício real, cancelamento pela tela, recarga e uso das duas abas.
- **Como rodar**: `pytest tests/ -v` ou `scripts/run_tests.sh`; `cargo test` em `rust/`; `node --test rust/tests/notes_tsv.test.js`. O E2E exige Playwright, que não está em `resouces/requirements.txt`, e não cobre Rust.
- **Capturas**: `python3 tests/e2e/test_webapp_e2e.py` grava nove `docs/img/webapp_*.png` a partir da página Python em modo demo. O modo demo dorme cerca de 1,8 s e ignora o cancelamento (`src/webapp.py:2258-2268`), então hoje não serve para capturar uma interrupção.
- `tests/test_orchestration.py` já usa barreiras e eventos com um `processar_pdf` falso, técnica útil para testar parada sem PDFs reais.

#### 10. Textos existentes sobre cancelamento

- Rota, nas duas versões: "Cancelamento solicitado. Finalizando arquivo atual..."
- Final em Python: "Processamento interrompido pelo usuário." (`src/webapp.py:2401`); na tela, título "Cancelado" e, na falta de mensagem, "Processamento interrompido." (2123).
- Final em Rust: "Processamento cancelado." (`rust/src/web.rs:364`), hoje inalcançável.
- Job já terminado, em Python: "Job já finalizado." (2716).
- Durante o cancelamento a página continua mostrando "Processando" e "Em andamento" (1928).
- Os termos variam entre "cancelado" e "interrompido".

## Handoff Summary

- **Intent-relevant finding**: não existe hoje uma interrupção que funcione de ponta a ponta. A rota de cancelamento existe nas duas versões, mas nenhuma tela a usa. Em Python ela só funciona entre arquivos no modo sequencial, não no paralelo, que é o padrão. Em Rust não tem efeito. Um cancelamento em Python ainda grava a planilha parcial, o contrário do descarte pedido.
- **Risks / follow-up**:
  - **Tempo máximo para parar (P-01)**: a menor unidade interrompível hoje é um PDF inteiro ou uma imagem inteira. Nenhum tempo foi medido.
  - **Reinício Rust (P-02)**: precisa ser criado, não ajustado.
  - **OCR Rust no Mac e no Linux (P-03)**: não existe; não há leitura longa a interromper nesses sistemas.
  - **Recarga da página (P-04)**: o job segue ativo e sem controle na tela.
  - **Dividendos (P-05)**: não há job nem estado; a chamada de OCR não tem ponto de parada.
  - **Duas abas (P-06)**: a marca compartilhada `activeJobId` precisa de regra clara.
  - **Estado dos botões (P-07) e termos (P-09)**: os botões de reinício e encerramento recusam a ação por mensagem, sem ficar desativados; há dois termos em uso.
  - **Resultado anterior (P-08, P-10)**: a tela apaga a tabela ao iniciar; após reinício só a planilha permanece.
  - Corrigir a porta padrão do reinício Python faz parte do caminho do botão "Reiniciar".
  - O comportamento de encerramento por sistema operacional é inferência e precisa de teste real em Windows, Mac e Linux.
