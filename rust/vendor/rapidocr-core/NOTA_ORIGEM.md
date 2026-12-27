# Cópia ajustada de `rapidocr-core`

- Origem: `rapidocr-core` 0.3.1 publicado no crates.io, repositório <https://github.com/White-NX/rapidocr-rs> (`crates/rapidocr-core`, commit `5c734148f4d3521ef8cfcf6d67c2a05bdd82e6cd`).
- Licença: Apache-2.0 (arquivo `LICENSE` desta pasta).
- Única mudança no código publicado: em `Cargo.toml`, a função `"api-24"` foi retirada da dependência `ort`. Assim a biblioteca aceita o ONNX Runtime 1.23.2, o último publicado para Mac Intel.
- Não copiados: `Cargo.lock`, `.cargo-ok` e `.cargo_vcs_info.json`, que não são usados na compilação.
- É usada só fora do Windows, por `path`, a partir de `rust/Cargo.toml`.
