## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-27T11:56:40Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | rust/src/web.rs > `receive_image` e rotas `/api/process-image` e `/api/process-image/start` | Não há `DefaultBodyLimit` em `rust/src` (nem havia no `HEAD`), então vale o limite padrão do axum, de 2 MB. Uma captura de tela maior que isso é recusada com o erro genérico de leitura do multipart, sem dizer que o problema é o tamanho. A versão Python não tem esse limite. As duas imagens de exemplo têm cerca de 0,5 MB, por isso os testes não pegam. O problema é anterior a esta parte, mas passa a importar agora que a leitura funciona. Conclusão tirada do código; não enviei uma imagem grande. | Definir um limite explícito e suficiente para a rota de imagem (por exemplo 20 MB), informar o motivo quando for excedido e testar com um envio maior que 2 MB. | New |
| R-02 | Minor | .gitignore | `rust/target/` não é ignorado: `git status` mostra `?? rust/target/` (6,8 GB). Para incluir `rust/vendor/` e os arquivos novos, um `git add rust` ou `git add -A` levaria os binários junto. O resumo do código só recomenda cuidado. | Acrescentar `rust/target/` ao `.gitignore` antes do commit. | New |
| R-03 | Minor | rust/src/ocr.rs > `load` | `RapidOcrConfig::ppocr_v6_small` mantém o padrão `intra_threads: 1` da biblioteca. O Python (`intra_op_num_threads: -1`) usa todos os núcleos. O resultado é o mesmo, mas a leitura em Rust tende a ser mais lenta do que precisa. Não medi o ganho. | Ajustar `inference.intra_threads` para o número de núcleos, ou registrar por que fica em 1. | New |
| R-04 | Minor | rust/tests/ocr_images.rs > `read_with_dir` e `link_assets` | `read_with_dir` apaga `EXTRATOR_OCR_DIR` no fim em vez de restaurar o valor anterior. Se o desenvolvedor ou a automação definir a variável, os testes seguintes passam a usar a pasta padrão, e o resultado depende da ordem de execução. | Guardar o valor anterior e restaurá-lo. | New |
| R-05 | Minor | rust/tests/ocr_assets.rs | Nenhum teste cobre um pacote correto cuja biblioteca extraída não confere, nem um pacote sem `lib/<biblioteca>`. A recarga após pânico ou erro do motor também não tem teste (o resumo do código já reconhece). | Acrescentar os dois casos de extração com o `Fixture` existente. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `cargo test --manifest-path rust/Cargo.toml` (Mac Intel) | Todos passaram, 0 falhas; `ocr_assets` 6, `ocr_images` 6, `ocr_web` 2 | Confirma o resultado declarado. As duas imagens foram lidas pelo motor real e bateram com o resultado escrito no teste. Apaguei a única pasta que a execução criou em `resouces/output/jobs/`. |
| Comparação de `rust/vendor/rapidocr-core` com o crate 0.3.1 do registro local | Só a linha `"api-24"` foi retirada, além de `NOTA_ORIGEM.md` e dos três arquivos não copiados | A nota de origem está correta. |
| `git check-ignore` em `rust/vendor`, `rust/src`, `rust/tests` | Nenhum arquivo ignorado | O commit não perde arquivos da parte. |
| Hashes dos três modelos em `default_models.yaml` do `rapidocr` 3.10.1 | Todos presentes | Os modelos vêm da lista publicada pelo pacote Python. |

### Summary

Não encontrei defeito crítico. Download, conferência de hash e extração estão seguros: o hash do pacote é conferido antes de abrir, o destino é fixo e o hash da biblioteca é conferido antes de instalar e de carregar. A ordem do texto e os pré-processamentos principais batem com o Python. O ponto a pesar antes de aprovar é o limite de 2 MB no envio de imagens (R-01).

Não verificado: o código de Windows não foi compilado (só o alvo `x86_64-apple-darwin` está instalado). Ele é, na leitura, o mesmo código anterior movido para um módulo, e o risco de compilação parece baixo. Linux e Mac Apple Silicon não foram executados. A cobertura de 80% das linhas novas não foi medida, porque ainda não há ferramenta em Rust.
