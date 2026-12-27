# Resumo do código: interromper a leitura de notas em Python (U1)

## Arquivos

| Arquivo | O que mudou |
|---|---|
| `src/processing_jobs.py` (novo) | `ProcessingJobManager` (um lock, um job ativo, ponto sem volta) e a limpeza de pastas do job |
| `src/webapp.py` | Rotas de notas usando o gerenciador, 409, `accepted`, `kind` e `phase`, limpeza antes de `cancelled`, botão, diálogo e estados na página, modo demonstração |
| `src/orchestration.py` | Entrega um arquivo por worker livre; `begin_commit` antes da estatística |
| `src/extratorNotasCorretagem.py` | `begin_commit` antes da estatística, no caminho normal e no de erro |
| `tests/test_processing_jobs.py` (novo) | 11 casos |
| `tests/test_interrupt_extraction.py` (novo) | 9 casos |
| `tests/test_interrupt_webapp.py` (novo) | 11 casos |
| `tests/e2e/test_interrupt_notes_e2e.py` (novo) | 7 casos com Playwright; não grava screenshots |
| `tests/test_webapp.py` | As duas leituras simuladas aceitam a assinatura nova |

## Decisões de implementação

- O gerenciador usa o mesmo `_PROCESS_JOBS` e `_JOBS_LOCK` que os testes atuais já usam.
- Quando a leitura falha, o servidor passa por `begin_commit` antes de registrar a falha. Assim, sob o mesmo lock, o job termina `cancelled` (com limpeza) se a parada foi pedida, ou `failed` se não foi. Um pedido que chegue depois desse ponto recebe `accepted: false` e a página mostra a falha.
- Pasta que não existe não conta como falha de remoção. A pasta de entrada nunca é apagada.
- Sem função de parada (linha de comando), o modo paralelo continua enfileirando todos os arquivos de uma vez, como antes. Por isso o Ctrl+C no modo paralelo continua sem impedir o início dos arquivos já enfileirados.
- Os parciais de jobs concluídos ou com falha continuam em disco, como antes.
- Modo demonstração: `e2e_sample.pdf` mantém o tempo de antes. O nome novo `e2e_interrupt.pdf` fica em andamento até a interrupção ou por 10 segundos.
- A confirmação usa o `<dialog>` nativo (foco em **Continuar processando**, Esc continua).

## Ambiente

- O `onnxruntime` não tem pacote para Python 3.14 neste Mac (x86_64). A pessoa responsável escolheu recriar `src/.venv` com Python 3.13.
- Os pacotes foram instalados com `--prefer-binary`.
- O `playwright` ficou na versão 1.59.0, porque a 1.66 não suporta macOS 13.
- `resouces/requirements.txt` não foi alterado.
- `black` e `ruff` foram instalados no `src/.venv` para o Step 11.

## Testes e cobertura

- Linha de base, antes de mudar código (`tests/` sem `tests/e2e`): 395 passaram, 0 falharam.
- Depois, mesmo conjunto: 426 passaram, 0 falharam.
- Comando da U1 (`unit-test-instructions.md`): 78 passaram, 0 falharam.
- Cobertura das linhas alteradas (`diff-cover` contra `main`): 84% nos arquivos já versionados. O `diff-cover` não conta arquivos ainda não versionados; `src/processing_jobs.py`, medido à parte, tem 97%.
- O código JavaScript da página é verificado pelos testes de ponta a ponta, mas não entra na medição de cobertura.

## Black e Ruff

- Arquivos novos: passam no Black e no Ruff.
- Arquivos alterados: nenhum aviso novo do Ruff em relação ao `HEAD`. Os avisos antigos continuam.
- O Ruff instalado recusa o `pyproject.toml` (regra desconhecida `W503`). Foi executado com `--isolated` e as mesmas regras por parâmetro. O arquivo não foi alterado.
- `src/webapp.py`, `src/orchestration.py`, `src/extratorNotasCorretagem.py` e `tests/test_webapp.py` já não passavam no Black antes e não foram reformatados. Em `webapp.py`, formatar só os trechos alterados misturaria indentações de 2 e 4 espaços. Se a verificação do GitHub rodar o Black no arquivo inteiro, ela vai falhar.

## Testes não executados

- Os testes de ponta a ponta que já existiam (`tests/e2e/test_webapp_e2e.py` e `tests/e2e/test_notes_table.py`): o primeiro regrava `docs/img/`.
- O comando de verificação aprovado completo (inclui os testes acima e `cargo test`).
- Windows e Linux: tudo rodou só em macOS.

## Desvios do plano

- 38 casos de teste novos, contra cerca de 24 previstos. Os 4 casos extras de ponta a ponta cobrem falha do pedido, pedido tarde demais, perda de contato, 404 e falha do job.
- Os testes de ponta a ponta no modo demonstração gravam planilhas de exemplo em `resouces/output/` (arquivos `dados_extraidos_20261226_*`). Elas não foram apagadas.

## Fora desta parte

Changelog, documentação e screenshots (U5). Dividendos, outra aba, recarga, reinício, encerramento e `POST /api/process` (U2).
