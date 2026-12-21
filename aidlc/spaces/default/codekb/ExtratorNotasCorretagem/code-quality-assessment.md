# Avaliação de Qualidade

## Resumo

O projeto possui um conjunto amplo de documentação, configuração de estilo e testes em pytest, incluindo testes de endpoints e orquestração. A base também contém módulos de runtime extensos, ferramentas legadas e documentação histórica divergente. Esta avaliação é uma inspeção estática; testes, builds, scripts SAST e programas do projeto não foram executados.

## Testes e cobertura

- `tests/` cobre funções de extração, normalização, ticker, ordenação, exportação, estatísticas, API web, OCR e orquestração. `tests/e2e/` cobre fluxos via Playwright e interação da UI.
- `pytest.ini` define diretório/padrões, marcadores, timeout de 300 segundos e configuração de coverage. `pyproject.toml` também contém opções pytest.
- A documentação reporta números e taxas diferentes (82, 100+ e alvos por módulo), sem evidência atual validada; esses valores não devem ser considerados resultado corrente.
- Para a iniciativa, `tests/test_webapp.py` valida o payload tabulado e sua presença, e existe E2E que mostra a área Sheets; não foi identificada asserção que clique no botão e valide a gravação no clipboard ou a colagem real.
- O arquivo `tests/test_review_unmapped_mappings.py` inclui diversos casos que verificam parsing ou simulam a lógica em vez de afirmar comportamento integral da função. Alguns testes de módulos auxiliares são conceituais ou possuem `pass`.
- Não se executou a suíte por instrução expressa.

## Lint, formato e tipos

- Ruff/Black/mypy são configurados em `pyproject.toml`. Ruff desabilita o lint para `src/validations/` e `scripts/`, embora essas pastas contenham scripts executáveis.
- `.bandit` seleciona checks e exclusões; `scripts/run_sast.sh` percorre `src/`, mas grava relatórios e não foi executado. `scripts/analyze_sast.py` chama ferramentas somente para `src/extratorNotasCorretagem.py`.
- `docs/SAST_RESULTS.md` e materiais relacionados relatam resultados e datas antigas, análise limitada e timeout de mypy; essas evidências não estabelecem estado atual de qualidade.
- `scripts/run_tests.sh` pode instalar pytest/pytest-cov quando ausentes, e `scripts/setup_and_generate.sh` cria ambiente virtual e instala dependências antes de executar o gerador. Ambos foram apenas lidos, não executados.
- Nenhum linter, formatador ou type checker foi executado.

## Organização e manutenibilidade

- `src/extratorNotasCorretagem.py` (cerca de 1.700 linhas) concentra leitura de PDF, regex, normalização, ticker, deduplicação, exportação e CLI.
- `src/webapp.py` (cerca de 2.700 linhas) combina rotas, jobs, interface inteira embutida, processamento de dividendos e apresentação.
- Há ampla lógica procedural, acesso direto a filesystem/configuração e funções com responsabilidades extensas; isso aumenta custo de alteração e revisão.
- Scripts exploratórios usam caminhos absolutos de ambientes de desenvolvimento, dependem de arquivos locais e, em alguns casos, escrevem mapeamentos. `src/validations/test_arvore.py` contém linha aparentemente corrompida. Nenhum desses scripts foi executado.

## Documentação e coerência

- README e guias cobrem instalação, uso de CLI, web, OCR, exportação e fluxo de cópia.
- A própria documentação atual explica que a tabela de notas mostra até 400 linhas enquanto a cópia e o download incluem todas. Essa distinção deve permanecer evidente para evitar percepção de perda de linhas.
- Existem referências históricas conflitantes: contagens antigas de teste/SAST; instruções de OCR usando ferramentas já substituídas; descrições diferentes de defaults de orquestração; quickstart com comando incompleto de instalação. `CHANGELOG.md` atualiza parte da evolução, mas não elimina todas as divergências.
- Não foi encontrado CI/CD de aplicação nos arquivos de projeto examinados.

## Segurança e confiabilidade

- **Configuração sensível**: foi observado valor de senha PDF em texto claro em `resouces/application.properties` e em scripts de depuração. O segredo não é reproduzido aqui. Deve ser removido/rotacionado e mantido fora de configurações versionadas; avaliar cópias em outras configurações antes de correção.
- **Rede/API**: a aplicação web usa host amplo como padrão, enquanto não foi observada autenticação geral nas rotas de upload/processamento/download. Endpoints administrativos têm habilitação de inicialização e proteções de estado, mas não identidade de usuário. Avaliar risco segundo a exposição real; não foi inferida uma política nova.
- **Tratamento de erros**: há `except Exception` e captura ainda mais ampla em caminhos de extração e auxiliares. Isso favorece continuidade do lote, mas pode esconder falhas e reduzir diagnóstico.
- **Arquivos**: o produto processa documentos e grava resultados locais; os padrões de `.gitignore` excluem PDFs/ZIPs, saídas financeiras e JSON. A análise não abriu dados de entrada nem exportações.
- Dependências são declaradas com limites inferiores sem lockfile; resultados de fontes externas de ticker podem variar com disponibilidade.

## Indicadores qualitativos

| Área | Avaliação | Evidência |
|---|---|---|
| Clareza de nomes | Razoável | Nomes do fluxo principal são reconhecíveis, mas há scripts e nomenclaturas históricas heterogêneas. |
| Tamanho/responsabilidade | Fraco | Dois módulos centrais muito grandes e com responsabilidades múltiplas. |
| Tratamento de erros | Fraco a razoável | Capturas amplas e alguns caminhos que retornam vazio; há logs no processamento principal. |
| Testes do caminho crítico | Razoável | Cobertura automatizada ampla; interação real de clipboard é lacuna para a intenção. |
| Reprodutibilidade | Fraca a razoável | Dependências sem pins; documentação não totalmente alinhada; scripts locais não portáveis. |
| CI/CD | Não identificado | Sem pipeline de aplicação observado; alegações SAST são documentação histórica. |

## Prioridades de acompanhamento para a iniciativa

1. Manter a separação entre preview (até 400 linhas) e TSV/download completos no contrato e no feedback visual.
2. Acrescentar teste focado na ação do botão de cópia/clipboard, incluindo fallback e conteúdo extenso quando possível.
3. Atualizar documentação apenas conforme o comportamento aprovado/observado; não tratar screenshots antigos ou claims de cobertura como validação.
4. Evitar refatoração ampla do núcleo como consequência incidental da melhoria da tabela.
