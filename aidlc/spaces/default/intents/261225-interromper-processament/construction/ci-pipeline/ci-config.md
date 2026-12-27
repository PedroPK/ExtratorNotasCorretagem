# Configuração da automação

Arquivo: [`.github/workflows/testes.yml`](../../../../../../../.github/workflows/testes.yml). GitHub Actions, em cada pull request para o `main` (e sob demanda). Baseado no `build-and-test-summary.md`, nos resultados (`test-results.md`) e nos `code-summary.md` das cinco partes.

## Onde roda

Linux, Windows, Mac Intel (`macos-15-intel`) e Mac Apple Silicon (`macos-latest`), com Python 3.13 e Rust estável. Repositório público: sem custo.

## O que faz

1. Instala as dependências e o Chromium.
2. No Mac e no Linux, roda `preparar_ocr`.
3. Testes Python, incluindo os de navegador, e testes Rust. Nenhum teste de navegador é pulado por estar na automação.
4. Só no Linux: cobertura mínima de 80% do código alterado (Python e Rust) e `scripts/check_quality.py`.
5. O job `Testes aprovados` junta o resultado de todas as máquinas.

Não há pacotes a publicar.

## Como bloquear o merge (você faz uma vez)

1. Abra o pull request desta entrega e espere a automação rodar, para o GitHub conhecer o nome da verificação.
2. No repositório: **Settings** → **Branches** → **Add branch ruleset** (ou **Add rule**).
3. Alvo: `main`.
4. Marque **Require a pull request before merging** e **Require status checks to pass**.
5. Em status checks, escolha **Testes aprovados**.
6. Salve.

## Limites

- A automação ainda não rodou no GitHub: só roda quando houver pull request. Windows, Linux e Mac Apple Silicon podem revelar falhas.
- O alerta de cobertura usa `--ignore-whitespace`, para não contar linhas em que só o recuo mudou.
