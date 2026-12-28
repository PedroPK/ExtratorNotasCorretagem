# Instruções de teste: interrupção imediata

## Preparação

O `src/.venv` já preparado (pytest e Playwright), Rust instalado e porta 8010 livre.

## Como rodar

```bash
src/.venv/bin/python -m pytest tests --cov=src --cov-report=xml
cargo test --manifest-path rust/Cargo.toml
node --test rust/tests/notes_tsv.test.js
python scripts/check_quality.py origin/main
```

## Metas de cobertura

Pelo menos 80% das linhas novas ou alteradas (`diff-cover`), em Python e em Rust.

## Simulações

Leitura presa de propósito dentro do processo leitor, para provar que ele é encerrado. Nenhum PDF real e nenhuma senha.
