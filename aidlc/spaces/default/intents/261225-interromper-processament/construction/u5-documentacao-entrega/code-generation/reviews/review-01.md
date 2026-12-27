## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T13:09:56Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | tests/e2e/test_webapp_e2e.py > função `_capture_page`; aidlc/spaces/default/intents/261225-interromper-processament/construction/u5-documentacao-entrega/code-generation/code-summary.md > Testes | O resumo diz que o Black nos arquivos Python alterados não achou diferenças, mas `black --check` reprova `tests/e2e/test_webapp_e2e.py`. Parte das diferenças já existia antes, mas o trecho novo de `_capture_page` (a chamada `page.route`) também está fora do formato. Nas práticas do time, o Black bloqueia a entrega no código alterado. | Formatar com Black o código novo (ou o arquivo inteiro) e corrigir a linha "Black ... sem diferenças" do resumo com o resultado real. | New |
| R-02 | Minor | pyproject.toml > configuração do Ruff; src/validations/debug_simple.py e debug_validation.py > blocos de importação | O Ruff não roda com a configuração do projeto (regra `W503` desconhecida, registrado no resumo). Com `--isolated` há avisos nos três scripts, inclusive de ordenação (I001) em blocos de importação que esta parte mexeu. Assim, a verificação Ruff exigida para o código alterado não pode ser confirmada. | Definir no Build and Test como o Ruff será rodado e corrigir os avisos das linhas alteradas. | New |
| R-03 | Minor | src/validations/test_pdf_extract.py > `sys.path.insert` e `zip_path` | O script usa caminhos absolutos deste computador (com o nome do usuário) e aponta para um ZIP que não existe mais; não roda em nenhuma máquina como está. O AC5.1.2 ("quando rodam, usam a senha") só foi verificado com ZIP simulado, e a rastreabilidade o marca como OK. O defeito já existia e está declarado no resumo. | Trocar os caminhos por relativos ao arquivo, como nos outros dois scripts, ou aceitar explicitamente a limitação. | New |
| R-04 | Minor | tests/test_senha_fora_do_codigo.py > `_linhas_com_senha_literal` | O teste só detecta literal passado como argumento nomeado ou atribuído a variável simples; não pega lista (`senhas = [...]`), dicionário, atributo nem argumento posicional, e cobre só os três scripts. A parte "não a encontro nos arquivos versionados" do AC5.1.1 depende de busca manual. Nesta revisão a busca não achou o valor antigo junto a palavra de senha em arquivos versionados ou novos. | Ampliar o teste para listas e coleções, ou registrar que o AC5.1.1 é verificado também por busca manual antes do commit. | New |
| R-05 | Minor | CHANGELOG.md > versão 1.9.0 | A senha antiga continua no histórico do git e aparecerá nas linhas removidas do pull request. Só o resumo do código avisa; quem usa a aplicação não lê esse arquivo e não é orientado a trocar a senha. Reescrever o histórico está fora do escopo. | Decidir na aprovação se o CHANGELOG ou o README deve recomendar a troca da senha, e avisar o responsável antes de abrir o pull request. | New |
| R-06 | Minor | README.md > imagens "Barra de progresso do extrato", "Tabela do extrato" e "Texto tabulado do extrato" (docs/img/webapp_progress.png, webapp_preview.png, webapp_sheets.png) | As três imagens regeradas são praticamente idênticas e todas mostram o estado "Concluído"; a legendada como barra de progresso não mostra um processamento em andamento. A lógica de captura já era assim. | Capturar `webapp_progress.png` durante o processamento ou ajustar a legenda. | New |
| R-07 | Minor | docs/img/webapp_notes_interrupted.png e docs/img/webapp_notes_preview.png > cartão "Arquivo gerado" | O nome do arquivo ultrapassa o cartão, defeito visível em imagens agora publicadas no README e no QUICKSTART. Está anotado no resumo, sem tratamento. | Decidir na aprovação se o layout é corrigido agora (nas duas cópias da página) ou registrado como pendência. | New |
| R-08 | Minor | README.md > seção "Interromper, Reiniciar e Encerrar" | O texto diz que o botão aparece "ao lado" do botão de processar; nas capturas (1600 px de largura) ele aparece abaixo, nas duas abas. | Trocar por "junto ao botão de processar" (também no QUICKSTART, que usa "ao lado"). | New |
| R-09 | Minor | tests/e2e/test_webapp_e2e.py > `test_capture_notes_interruption` e `test_capture_dividends_interruption` | Os dois testes novos são ignorados quando `CI` está definido, e o NFR4 diz que os testes de ponta a ponta não podem ser ignorados na automação. | Levar para a etapa de CI a remoção ou o ajuste do `skipif` (de todos os testes e2e). | New |
| R-10 | Minor | aidlc/spaces/default/intents/261225-interromper-processament/construction/u5-documentacao-entrega/code-generation/code-summary.md > Testes e Não verificado | Nesta revisão foram rodados só os 7 casos de `tests/test_senha_fora_do_codigo.py` (passaram). A suíte `pytest tests` não foi rodada porque os e2e regravam `docs/img/`; o resultado de 495 testes não foi confirmado. A meta de 80% das linhas alteradas ainda não foi medida. `coverage.xml` segue na raiz, não ignorado pelo git. | No Build and Test, rodar a suíte completa e o `diff-cover`; não incluir `coverage.xml` no commit. | New |

### Verificações feitas

- Afirmações de documentação conferidas no código, sem divergência: limite de 50 MB só em Rust, reinício Rust pelo mesmo executável, reinício Python vigiando a porta configurada, ausência de estatística e apagamento de parciais na interrupção, confirmação de Reiniciar e Encerrar só com processamento ativo, sistemas atendidos por `preparar_ocr` e tamanho dos modelos (cerca de 31 MB).
- Não verificado: os tempos de 4 s e 14 s, o reinício real e o comportamento em Windows e Linux.
- Capturas em `docs/img/`: nenhum caminho pessoal nem dado real visível.
- A tag `v1.9.0` adiada para depois do merge é coerente com o plano e com o AC5.2.3.

### Summary

A documentação confere com o código nos pontos verificados, as capturas não expõem dados pessoais e os três scripts leem a senha da configuração. O ponto a pesar na aprovação é o Black, que reprova o arquivo de testes e2e apesar de o resumo afirmar o contrário; os demais achados são menores.
