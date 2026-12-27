# Resumo do código: interromper, reiniciar e encerrar em Rust (U3)

## O que foi construído

A versão Rust passa a interromper processamentos, aceitar um por vez, retomar o acompanhamento ao recarregar, e Reiniciar e Encerrar param antes de agir. O Reiniciar agora sobe de fato uma nova instância.

## Arquivos

| Arquivo | Mudança |
|---|---|
| `rust/src/jobs.rs` (novo) | Gerenciador: um lock, ponto sem volta, falhar a parada, último job, ação do sistema |
| `rust/src/web.rs` | Rotas do contrato C1, job encerrado na própria thread, temporários, nome do arquivo, demonstração, Reiniciar e Encerrar |
| `rust/src/pipeline.rs`, `orchestration.rs` | `ReadControl` (job, parada, ponto sem volta, leitura substituível); parada não grava estatística |
| `rust/src/dividends.rs` | Ordenação pela data |
| `rust/src/lib.rs` | Declara o módulo `jobs` |
| `rust/assets/notes.html` | Página gerada do `HTML_PAGE` interpretado de `src/webapp.py` |
| `rust/src/listing.rs`, `rust/tests/parity.rs` | Correção de compilação do `zip` 9 que já estava sem commit |
| `rust/tests/{jobs,interrupt_extraction,interrupt_web,system_routes}.rs`, `web_support/mod.rs` (novos) | Testes |
| `tests/e2e/test_interrupt_rust_e2e.py` (novo) | 4 testes de ponta a ponta |

`rust/assets/notes.html` foi gravado por um script Python: ele lê o valor de `HTML_PAGE`, repõe os 16 `data-testid` que só a página Rust tinha e confere os dois marcadores.

## Decisões

- A linha de comando usa `process_path` sem `ReadControl`: não há parada nem ponto sem volta.
- Nos testes, a leitura de notas, a leitura de imagem, a pasta de trabalho e a ação do sistema são trocadas por `WebDeps` e `router_with`.
- Mac e Linux: o reinício usa `exec` com o mesmo executável e argumentos. Windows: cria outro processo com console novo. A nova instância tenta a porta por até 10 s.
- Um pânico na leitura de um arquivo perde só esse arquivo (status `error`, mensagem no log) e os demais seguem, nos modos sequencial e paralelo, como no Python. Vale também para a linha de comando. Com parada pedida, o job termina `cancelled`.
- Um pânico fora da leitura do arquivo (por exemplo, no aviso de andamento) ainda vira falha do job no processamento controlado. A leitura de imagem com pânico também termina `failed`.
- O teste de ponta a ponta é pulado, com o motivo, quando não há `cargo` no PATH. Na automação do GitHub o `cargo` precisa estar instalado, senão os 4 testes aparecem como pulados e não como falha.
- O `rustfmt` foi aplicado aos arquivos alterados, o que também reformatou linhas antigas deles (por exemplo em `dividends.rs`). Em `listing.rs` só o trecho do `zip` 9 foi formatado.

## Testes executados

- `cargo test`: 50 passaram (18 antes da mudança). Novos: 8 de gerenciador, 8 de leitura, 8 de rotas, 7 de sistema e ordenação, 1 de unidade em `web.rs`.
- `node --test rust/tests/notes_tsv.test.js`: 1 passou.
- `pytest tests/e2e/test_interrupt_rust_e2e.py`: 4 passaram.
- `cargo clippy --all-targets`: restam só avisos em código que já existia.
- Black passou no teste Python. O Ruff não lê a configuração de `pyproject.toml` (regra `W503` desconhecida); passou com `--isolated`.

## Não verificado

- O reinício no Windows não pode ser testado neste Mac.
- Nada foi rodado no Linux.
- A cobertura em Rust não tem ferramenta; o piso de 80% não foi medido.
- Confirmação, falha do pedido, "terminou antes" e aviso sem resultado anterior são comportamento da página copiada; não há teste de ponta a ponta deles contra o servidor Rust.
- A falha do próprio encerramento da parada (`cancelling` para `failed`) só é testada no gerenciador.

## Diferenças em relação ao plano

- `rust/src/bin/webapp.rs` não precisou mudar: o reinício ficou em `web.rs`.
- Um teste de unidade existente em `web.rs` foi reescrito para o gerenciador e há um novo para o nome do arquivo.
- O envio sem arquivo PDF ou ZIP com nome aceitável responde 400; um nome recusado é ignorado.

## Observado e não alterado

- O servidor Rust não define limite de corpo, então vale o padrão do axum (2 MB por envio). A versão Python não tem esse limite. Não testado.
- A página copiada mantém os dois achados menores abertos da U2.
