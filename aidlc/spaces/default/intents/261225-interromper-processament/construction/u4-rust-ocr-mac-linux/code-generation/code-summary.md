# Resumo do código: leitura de imagens em Rust no Mac e no Linux (U4)

## O que foi construído

No Mac e no Linux, a versão Rust lê imagens de dividendos com os modelos do RapidOCR usados pelo Python. O comando `preparar_ocr` baixa e confere os arquivos uma vez. Quando não dá para ler, o erro traz o motivo; no Windows, o erro do leitor do sistema também deixou de ser escondido.

## Arquivos

| Arquivo | Mudança |
|---|---|
| `rust/vendor/rapidocr-core/` (novo) | Cópia da 0.3.1 sem a exigência `api-24`, com licença e `NOTA_ORIGEM.md` |
| `rust/Cargo.toml`, `Cargo.lock` | Biblioteca por `path` fora do Windows (`load-dynamic`); `sha2`, `tar`, `flate2`; binário `preparar_ocr` |
| `rust/src/ocr_assets.rs` (novo) | Lista por sistema, endereços e hashes, pasta, download por temporário, extração, dicionário, conferência |
| `rust/src/bin/preparar_ocr.rs` (novo) | Comando de preparação |
| `rust/src/ocr.rs` | Motor reaproveitado, descartado após falha ou pânico; texto na ordem do Python; motivo de cada falha |
| `rust/src/lib.rs` | Declara o módulo `ocr_assets` |
| `.gitignore` | Ignora `rust/ocr-assets/` |
| `rust/tests/{ocr_assets,ocr_images,ocr_web}.rs` (novos) | 14 testes |

`rust/src/dividends.rs` não precisou mudar: a interpretação já dá o mesmo resultado do Python. A rota web também não mudou.

## Decisões

- O `preparar_ocr` se identifica como `extrator-notas/<versão>`: sem identificação, o modelscope.cn responde 403.
- O dicionário é lido do metadado `character` do modelo por um leitor mínimo de protobuf, sem carregar o ONNX Runtime.
- A imagem é convertida para RGB descartando a transparência, como o `convert("RGB")` do Python.
- Os hashes dos quatro pacotes do ONNX Runtime conferem com os publicados pelo GitHub na release 1.23.2. Os hashes das bibliotecas foram calculados desses pacotes.
- No Windows, `preparar_ocr` só informa que não há o que preparar.

## Testes executados (Mac Intel)

- Antes da mudança, `cargo test`: 50 passaram.
- Depois, `cargo test`: 64 passaram, 0 falhas. Novos: 6 de preparação, 6 de leitura das imagens, 2 de rota.
- `cargo run --bin preparar_ocr`: baixou e conferiu tudo; a repetição não baixou nada.
- `rustfmt --check` nos arquivos da U4 (menos a cópia da biblioteca): sem diferenças.
- `cargo clippy --all-targets`: só avisos em código que já existia.

## Testes escritos e não executados

Nenhum neste Mac. Eles não rodaram em Linux, Mac Apple Silicon nem Windows. `ocr_images.rs` e `ocr_web.rs` não compilam no Windows de propósito.

## Não verificado

- O código de Windows em `ocr.rs` não foi compilado (só o alvo `x86_64-apple-darwin` está instalado).
- Os pacotes do ONNX Runtime para Linux e Mac Apple Silicon foram baixados e tiveram os hashes calculados, mas a biblioteca não foi carregada.
- Recarga após pânico e reaproveitamento do motor não têm teste direto.
- A cobertura de 80% não foi medida: não há ferramenta em Rust.

## Diferenças em relação ao plano

Nenhuma no escopo. A pasta preparada ocupa 70 MB (31 MB de modelos e 40 MB de ONNX Runtime).

## Observado

- Uma leitura leva cerca de 14 s em modo de desenvolvimento (`cargo run`, o comando do `README.md`) e cerca de 4 s com `--release` (tempo do teste de uma imagem, com a carga do motor). Vale tratar na documentação (U5).
- A biblioteca liga as funções padrão do pacote `image`: a compilação ficou mais demorada e, fora do Windows, mais formatos de imagem passam a ser aceitos.
- A automação no GitHub precisa rodar `preparar_ocr` antes dos testes.
- `rust/target/` não está no `.gitignore` (já era assim); cuidado ao adicionar arquivos ao commit.
