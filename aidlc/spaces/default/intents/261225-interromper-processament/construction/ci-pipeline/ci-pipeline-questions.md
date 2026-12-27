# Perguntas sobre a automação no GitHub

Já está decidido: GitHub Actions, em Windows, Mac e Linux, a cada pull request para o `main`; os testes precisam passar antes do merge; cobertura mínima de 80% no código alterado; Black, Ruff, `cargo fmt` e `cargo clippy` só no código alterado; não há pacotes a publicar. O repositório é público, então as máquinas do GitHub não têm custo.

## Q1. Em quais Macs rodar?

A. Nos dois: Intel e Apple Silicon. Cobre o seu computador e os Macs novos. (sugerida)

B. Só Intel, como o seu.

C. Só Apple Silicon.

X. Other (please specify)

[Answer]: A

## Q2. Como impedir o merge com teste falhando?

A. Você liga a proteção do branch `main` nas configurações do GitHub, seguindo um passo a passo que eu deixo escrito. O GitHub passa a bloquear o merge. (sugerida)

B. Sem bloqueio: os testes rodam e mostram o resultado, e você decide no momento do merge.

X. Other (please specify)

[Answer]: A
