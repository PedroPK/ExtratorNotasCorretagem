# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

- **Integration branch**: main
- Criamos um branch curto a partir do `main` para cada assunto: `feature/<assunto>` ou `fix/<assunto>`.
- O trabalho entra no `main` por pull request, com merge commit; não usamos squash.
- Só na entrega "interromper processamento" (dezembro de 2026): as partes se juntam em `feature/interromper-execucao`, e um único pull request leva tudo ao `main`. Nenhuma parte entra direto no `main`.
- Como orientação, não como regra fixa, deixamos os arquivos de instalação do AI-DLC fora do `main`; a pasta `aidlc/` vai junto com o código. O fluxo está em `docs/AIDLC_BRANCHES.md`.
- Escrevemos mensagens de commit curtas, com prefixo de tipo (`feat:`, `fix:`, `docs:`, `chore:`).

## Walking Skeleton

- Só na entrega "interromper processamento": começamos por uma fatia fina que funciona de ponta a ponta. Ela interrompe uma leitura de notas em andamento na versão Python, do botão na página até a prova de que o processamento parou. O restante vem depois.
- Essa escolha não vale automaticamente para outras entregas.

## Testing Posture

- **Methodology**: test-after
- **Methodology evidence**: A pessoa responsável escolheu, na entrevista de 26/12/2026 (Q2, opção A), escrever os testes depois de cada parte do código.
- **Ordering**: Implementamos cada camada testável e, em seguida, escrevemos e executamos os testes dessa camada.
- Os testes cobrem pelo menos 80% das linhas do código novo ou alterado. A cobertura total é só informada e não bloqueia a entrega.
- Os testes devem rodar no GitHub a cada pull request, em Windows, Mac e Linux, e passar antes do merge. Em 26/12/2026, essa automação ainda precisava ser criada.
- Usamos pytest e Playwright na versão Python, `cargo test` na versão Rust e `node --test` para a cópia da tabela na página Rust.
- Em 26/12/2026, a versão Rust ainda não tinha ferramenta de cobertura; é preciso escolher uma para verificar os 80%.
- Nos testes de concorrência, controlamos o processamento com barreiras, eventos e uma leitura simulada, sem PDFs reais.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

- A aplicação roda no computador de quem a usa. Não há ambientes de homologação ou produção nem publicação automática.
- Uma versão fica disponível quando o pull request entra no `main`. Quem usa atualiza o código e reinicia a aplicação.
- Marcamos cada versão pronta com um registro em `CHANGELOG.md`, com número e data, e uma tag do git. Em 26/12/2026, quando adotamos as tags, nenhuma versão tinha uma.
- Quando o comportamento visível muda, atualizamos a documentação, incluindo `README.md` e `docs/QUICKSTART.md`. Quando a tela muda, atualizamos também os screenshots em `docs/img/`.

## Code Style

- As verificações automáticas bloqueiam a entrega, só no código alterado: Black e Ruff em Python, `cargo fmt` e `cargo clippy` em Rust.
- Em Python, a configuração está em `pyproject.toml`, que também define o mypy para tipos. Usamos Bandit para a análise de segurança. mypy e Bandit não fazem parte das verificações que bloqueiam.
- Em Rust, usamos os padrões do `cargo fmt` e do `cargo clippy` enquanto não houver configuração própria.
- Os nomes seguem as convenções de cada linguagem, com termos em português e inglês.
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
