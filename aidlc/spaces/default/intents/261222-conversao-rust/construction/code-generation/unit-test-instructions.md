# Instruções de teste da geração de código

## Framework

- Versão Rust: `cargo test` no crate em `rust/`
- Versão Python: pytest já configurado em `pytest.ini`

O runner Rust precisa existir antes do primeiro teste. Se `cargo` não estiver no PATH, a geração para e o fato é registrado; não se troca o alvo de qualidade.

## Comandos

Rodar a partir da raiz do repositório:

```
cargo test --manifest-path rust/Cargo.toml
```

```
python -m pytest tests/test_execution_stats.py tests/test_extrator.py -q
```

A suíte Python completa fica para Build and Test:

```
python -m pytest tests -q --ignore=tests/e2e
```

## Volume

Estratégia Minimal: um teste verificável por requisito, com piso de um caminho feliz por componente. Cerca de 15 testes Rust.

## Cobertura

Este escopo express não impõe piso de 80%. Build and Test confere que a suíte Python existente permanece verde.

## Dados de teste

Usar fixtures já presentes em `tests/` e PDFs de exemplo do repositório quando existirem. Não commitar PDFs reais de notas.

## Mocks

PDF e OCR podem usar fixtures pequenas. A paridade compara operações e conteúdo útil, não bytes idênticos de XLSX.
