# Evidências das práticas

Leitura feita no commit `af7a223`, em `feature/interromper-execucao`, por um único participante (`aidlc-pipeline-deploy-agent`), sem agentes de apoio. Testes, builds, análises e a aplicação não foram executados. As decisões vêm da [entrevista](practices-discovery-questions.md), concluída em 26/12/2026.

## O que foi inspecionado

| Fonte | O que informou |
| --- | --- |
| `code-structure.md` | Organização das versões Python e Rust, arquivos de teste e scripts |
| `technology-stack.md` | Ferramentas de teste e de estilo, versões mínimas |
| `dependencies.md` | Dependências de teste não declaradas (Playwright, `pytest-timeout`) |
| `code-quality-assessment.md` | Quantidade de testes, falta de workflows, lacunas nos testes de interrupção |
| `architecture.md` | Aplicação local, sem ambientes de implantação; página mantida em duas cópias |
| `business-overview.md` | Uso pessoal e local; diferenças entre as versões |
| [Resumo da iniciativa](../../ideation/approval-handoff/initiative-brief.md) e respostas da ideação | Python primeiro, Rust depois, mesma entrega; testes nos três sistemas |
| `project-description.json` | Pedido original: changelog, documentação, screenshots e testes da interrupção |
| Histórico do git | Branches, merges, mensagens, tags |
| `docs/AIDLC_BRANCHES.md`, `AGENTS.md`, `.cursor/rules/` | Fluxo de branches e regra de entrega |
| `docs/TESTING.md`, `tests/README.md`, `pytest.ini` | Metas e execução dos testes |
| `pyproject.toml`, `.bandit`, `rust/Cargo.toml` | Configuração de estilo e segurança |
| `scripts/` | Testes, análise estática e preparação do pull request |
| `aidlc/spaces/default/memory/org.md` | Padrões do AI-DLC, usados só como sugestão |

Os seis primeiros arquivos ficam em `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/`.

## O que está estabelecido

| Prática | Evidência |
| --- | --- |
| `main` recebe o trabalho | Pull requests #28 a #35, de 18 a 26/12/2026, todos para o `main` |
| Merge commit, sem squash | Os oito pull requests aparecem como `Merge pull request` |
| Branches `feature/` e `fix/` | `feature/tabela-operacoes`, `fix/metricas-workers` e outros; regra em `.cursor/rules/ship-implementation.mdc` |
| Branch `-pr` sem os arquivos do AI-DLC | `docs/AIDLC_BRANCHES.md`, `scripts/aidlc-prepare-pr.ps1` e o pull request #34 |
| Código e testes no mesmo commit | Por exemplo, `2dbca1b`, `c55aa01`, `4777c32` e `633cc3a` |
| Sem execução automática de testes | Nenhum arquivo de workflow no repositório nem no histórico |
| Versões registradas no changelog | `CHANGELOG.md`, até 1.8.0; nenhuma tag no git |
| Testes nos três sistemas | Resposta Q3 de `approval-handoff-questions.md` |

O uso constante de pull requests é recente. Até 18/12, os commits iam direto para o `main`. Em 21/12, cinco commits de documentação e scripts do AI-DLC também entraram sem pull request.

## Decisões da entrevista

A Q1 e a Q5 valem só para esta entrega. As demais valem para o projeto.

| Pergunta | Resposta | Decisão |
| --- | --- | --- |
| Q1. Primeira fatia | A | Primeiro, interromper uma leitura de notas na versão Python, do botão até a prova de que parou |
| Q2. Quando testar | A | Testes depois de cada parte do código |
| Q3. Cobertura | A | Pelo menos 80% do código novo ou alterado; o total é só informado |
| Q4. Testes no GitHub | A | A cada pull request, em Windows, Mac e Linux; precisam passar antes do merge |
| Q5. Chegada ao `main` | A | As partes se juntam no branch da funcionalidade, e um único pull request leva tudo |
| Q6. Versão pronta | A | Changelog e tag no git |
| Q7. Estilo | A | As verificações automáticas de Python e Rust bloqueiam, só no código alterado |
| Q8. Regras permanentes | B, C e um pedido | Sem push forçado; sem segredos em commits; changelog, documentação e screenshots atualizados; remover a senha de PDF de `resouces/application.properties` |

A Q7 não citava as ferramentas. Black e Ruff já são usados no projeto; `cargo fmt` e `cargo clippy` são as ferramentas padrão do Rust e ainda não têm configuração própria nele.

## O que foi inferido antes da entrevista

- **Ordem entre código e testes:** um commit com código e testes não mostra qual veio primeiro. A Q2 resolveu a dúvida.
- **Cobertura:** `tests/README.md` lista metas de 85% para o extrator e 90% para a configuração, mas nenhuma ferramenta as exige. O percentual atual não foi medido. A meta que vale agora é a da Q3.
- **Execução automática:** `docs/TESTING.md` lista GitHub Actions como próximo passo. A Q4 transformou esse interesse em decisão.
- **Primeira fatia de ponta a ponta:** o histórico não mostra essa prática; a versão Rust entrou quase inteira em um commit (`42b9cc8`). A Q1 a adota nesta entrega.

## Candidatas a regra fixa

Estavam escritas no repositório como regras. A Q8 definiu quais passam a ser permanentes.

| Candidata | Onde está | Resultado |
| --- | --- | --- |
| Não levar os arquivos de instalação do AI-DLC ao `main` | `docs/AIDLC_BRANCHES.md` e `.cursor/rules/aidlc-branches.mdc` | Não escolhida; continua só como orientação |
| Não fazer push forçado | `.cursor/rules/ship-implementation.mdc` | Regra fixa |
| Não incluir segredos em commits | `.cursor/rules/ship-implementation.mdc` | Regra fixa |
| Atualizar changelog, documentação e screenshots a cada entrega | `.cursor/rules/ship-implementation.mdc` e pedido original | Regra fixa |

## Divergências encontradas

- **`main` avançou depois do levantamento.** O `main` está em `ea6f4c9`, que troca a biblioteca Rust `zip` da versão 2.6.1 para a 9.0.5. O branch atual e `technology-stack.md` ainda têm a 2.6.1. Uma simulação do merge não acusou conflitos, mas nada confirma que a versão Rust compila ou passa nos testes com a biblioteca nova.
- **`scripts/run_tests.sh` não acusa falhas.** Ele termina com `echo`, então devolve sucesso mesmo quando o pytest falha. A automação da Q4 não pode depender dele como está.
- **`scripts/run_sast.sh` pode informar sucesso indevido.** A contagem do Ruff procura um campo que não existe no formato JSON da ferramenta, e o resultado do Black é descartado por `|| true`. A afirmação "100% formatado" do README não serve como comprovação, e o script não serve, como está, para o bloqueio da Q7.
- **Testes de ponta a ponta ignorados na automação.** Eles não rodam quando a variável `CI` está definida, como acontece no GitHub Actions.
- **Nomes de branch divergentes.** `AGENTS.md` cita `harness/cursor` e `harness/vscode`; o fluxo documentado e o branch existente usam `aidlc/`.
- **O fluxo do AI-DLC não cobre o Claude Code.** Os scripts aceitam só `cursor` e `vscode`. A inclusão de `.claude` na lista de arquivos retirados do pull request existe apenas como alteração local, sem commit.
- **Regra de entrega cumprida em parte.** `docs/RELEASE_NOTES.md` para na versão 1.7.5, enquanto o changelog está na 1.8.0.
- **Segredo versionado.** Em 26/12/2026, a pedido da pessoa responsável, `pdf.password` ficou vazio em `resouces/application.properties`; a alteração ainda não tem commit. A mesma senha continua em outros lugares:
  - `src/validations/debug_simple.py`, linha 40;
  - `src/validations/debug_validation.py`, linha 64;
  - `src/validations/test_pdf_extract.py`, linha 25;
  - histórico do git já enviado ao GitHub.

## O que continua incerto

**Pendências da senha de PDF, sem decisão**

1. O que fazer com a senha nos três scripts de `src/validations/`.
2. O que fazer com a senha no histórico do GitHub. Retirá-la de lá exigiria push forçado, que a nova regra proíbe.

**Propostas que a entrevista não tratou**

Não foram confirmadas e, por isso, não estão em `team-practices.md`.

3. Desfazer uma entrega com problema revertendo o merge do pull request. O fluxo atual permite, mas nenhum documento descreve o procedimento.
4. Manter, ao alterar um arquivo, o idioma já usado nele.
5. Pedir a aprovação da pessoa responsável para a primeira fatia antes de seguir com o restante.

**Detalhes para as próximas etapas**

6. Qual ferramenta mede a cobertura em Rust.
7. Como aplicar a cobertura e as verificações de estilo só ao código alterado.
8. Como executar os testes de ponta a ponta no GitHub, já que seriam ignorados ali como estão.
9. Formato do nome das tags e se as versões anteriores também recebem uma.
