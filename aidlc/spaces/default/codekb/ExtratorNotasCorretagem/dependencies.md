# Dependências

## Dependências externas declaradas

| Pacote | Limite declarado | Uso principal |
|---|---:|---|
| pdfplumber | `>=0.10.3` | Leitura de texto/tabelas de PDF. |
| pandas | `>=2.0.0` | DataFrames e preparação/exportação de dados. |
| tqdm | `>=4.65.0` | Progresso de processamento. |
| requests | `>=2.25.1` | Integrações HTTP do mapeamento. |
| openpyxl | `>=3.0.0` | Arquivos XLSX. |
| fastapi | `>=0.115.0` | APIs e aplicações web. |
| uvicorn | `>=0.30.0` | Servidor ASGI. |
| python-multipart | `>=0.0.9` | Upload de arquivos. |
| httpx | `>=0.27.0` | Cliente HTTP e suporte a testes. |
| pillow | `>=10.0.0` | Decodificação/processamento de imagem. |
| rapidocr | `>=3.0.0` | OCR local. |
| onnxruntime | `>=1.17.0` | Runtime do modelo OCR. |
| pytest | `>=7.0.0` | Testes. |
| pytest-cov | `>=4.0.0` | Cobertura pytest. |

Playwright é importado pelo E2E, mas não aparece em `resouces/requirements.txt`; sua instalação é requisito operacional separado. Não foi identificado lockfile nem inventário de versões instaladas.

`scripts/run_tests.sh` instala pytest e pytest-cov se pytest não estiver disponível; `scripts/run_sast.sh` e `scripts/analyze_sast.py` pressupõem ferramentas Ruff, Bandit, mypy e Black instaladas separadamente. `scripts/setup_and_generate.sh` cria/ativa `.venv`, atualiza pip e instala a lista de requisitos antes de executar o gerador. Nenhum desses scripts foi executado.

## Dependências internas

```text
CLI (extratorNotasCorretagem)
 ├─ config
 ├─ feature_flags
 ├─ orchestration (opcional)
 ├─ PDF/DataFrame/exportação
 └─ application.properties + tickerMapping*.properties

webapp
 ├─ extratorNotasCorretagem
 ├─ config
 ├─ feature_flags + orchestration (opcional)
 ├─ Pillow + rapidocr/onnxruntime (dividendos)
 └─ filesystem (uploads/jobs/exports/logs)

stats_webapp
 └─ execution_stats
      └─ JSON em resouces/output/stats

gerar_ticker_mapping
 ├─ config
 ├─ tickerMapping*.properties
 └─ requests/fontes externas opcionais

collect_asset_descriptions / sanitize_tickers / review_unmapped_mappings
 ├─ config ou arquivos .properties
 └─ pdfplumber (coleta)
```

## Armazenamento e acoplamento

- Os módulos compartilham estado via configuração, DataFrames e filesystem; não há camada de repositório nem banco.
- `webapp.py` importa e coordena o processamento principal diretamente. `orchestration.py` chama funções do núcleo e grava parciais no diretório de jobs.
- Arquivos `.properties` concentram configuração operacional e dados de ticker. A configuração analisada contém uma senha PDF em claro; o valor foi omitido.
- Testes alteram configuração/caminhos via monkeypatch e usam diretórios temporários. O E2E inicia o servidor como subprocesso.

## Considerações

- Limites mínimos permitem atualizações transitivas não reprodutíveis; considerar arquivo de lock se for requisito do processo de release.
- `rapidocr` e `onnxruntime` são dependências pesadas de OCR; carregamento/modelo pode afetar primeira execução e recursos locais, conforme documentação.
- Integrações de mapeamento fazem a resolução depender de disponibilidade e comportamento de fontes externas quando o fallback é acionado.
