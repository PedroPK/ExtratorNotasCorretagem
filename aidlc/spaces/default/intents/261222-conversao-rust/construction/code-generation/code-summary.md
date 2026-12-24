# Resumo da geração de código: versão Rust

## O que foi entregue

A versão Rust vive em `rust/` e lê a mesma configuração e os mesmos mapeamentos em `resouces/`. A aplicação Python em `src/` permanece; a única mudança nela é o campo aditivo `implementation: python` no JSON de execução. A versão Rust grava `implementation: rust`.

## Como executar

Na raiz do repositório, com o toolchain Rust e o linker MSVC disponíveis:

```
cargo test --manifest-path rust/Cargo.toml
cargo run --manifest-path rust/Cargo.toml --bin extrator -- --year 2025 --sort-by name
cargo run --manifest-path rust/Cargo.toml --bin webapp -- --no-open-browser
cargo run --manifest-path rust/Cargo.toml --bin stats_webapp -- --no-open-browser
cargo run --manifest-path rust/Cargo.toml --bin collect_asset_descriptions
cargo run --manifest-path rust/Cargo.toml --bin gerar_ticker_mapping
cargo run --manifest-path rust/Cargo.toml --bin sanitize_tickers
cargo run --manifest-path rust/Cargo.toml --bin review_unmapped_mappings
```

A CLI usa `input.folder` e `output.folder` de `resouces/application.properties`. A web de notas sobe na porta 8000; o dashboard, na 8011.

Suíte Python usada nesta etapa:

```
python -m pytest tests/test_execution_stats.py tests/test_extrator_main.py tests/test_implementation_field.py tests/test_stats_webapp.py -q
```

## Decisões principais

- Crate único com biblioteca compartilhada e binários para CLI, web, dashboard e utilitários de mapeamento.
- PDF aberto com `lopdf` (senha de `pdf.password`) e texto extraído com `pdf-extract`. As operações saem do padrão `1-BOVESPA` já usado como fallback na versão Python.
- Números brasileiros, mapeamento em seis estágios, filtro de ano, filtro de ticker, deduplicação por data e exportação CSV/XLSX/JSON seguem as regras do código Python.
- Paralelo local com threads, parciais em `orchestration.jobs.folder` e a mesma precedência de flag: argumento, `EXTRATOR_ORQUESTRATION`, `orchestration.enabled`.
- HTTP com Axum. OCR de dividendos usa Windows.Media.Ocr quando disponível; o parser de texto é o mesmo da aplicação Python.
- Páginas HTML incluem `data-testid` nos controles interativos.
- Os jobs web recebem o progresso sequencial ou paralelo, incluindo as instâncias e os arquivos ativos. A cópia da tabela usa tabulações e quebras de linha reais, com escape de campos.

## Testes

- 15 testes Rust, incluindo paridade com a referência Python: no PDF real do ZIP de entrada, as 61 operações coincidem no conteúdo útil (`Data`, `Ticker`, `Operação`, `Quantidade`, `Preço`). A ordem de extração pode diferir; a exportação ordena por data e ticker.
- 70 testes Python passaram nos arquivos desta etapa, inclusive o campo novo `implementation`.

## Limites conhecidos

- A extração Rust usa o texto da página e o padrão `1-BOVESPA`. Tabelas de 11 colunas do pdfplumber não foram reimplementadas célula a célula; no PDF de referência isso não alterou o conjunto de operações.
- O OCR depende do mecanismo do Windows. Sem texto reconhecido, o parser devolve lista vazia em vez de inventar linhas.
- `gerar_ticker_mapping` em Rust usa heurística local; a busca web da versão Python não foi refeita nesta entrega.
- O botão de reinício ainda não reinicia o processo Rust, e o cancelamento de jobs ainda não interrompe o processamento.
- NFR3 (testes primeiro) permanece como pedido do produto; a ordem efetiva foi test-after, conforme o contrato desta etapa.
