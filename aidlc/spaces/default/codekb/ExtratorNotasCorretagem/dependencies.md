# Dependências

## Externas

| Categoria | Pacotes | Uso |
|---|---|---|
| Web | FastAPI, Uvicorn, python-multipart | HTTP, upload e servidor |
| Dados | pandas, openpyxl | DataFrame e exportações |
| PDF | pdfplumber | texto/tabelas |
| Imagem | Pillow, RapidOCR, ONNX Runtime | OCR |
| Rede | requests, httpx | fontes externas/testes |
| Testes | pytest, pytest-cov, Playwright | suítes |
| Qualidade | Ruff, Black, mypy | lint/formatação/tipos |

## Grafo interno

```text
webapp.py
├── extratorNotasCorretagem.py
│   ├── config.py
│   └── filesystem
├── feature_flags.py
│   └── config.py
└── orchestration.py
    ├── extratorNotasCorretagem.py
    └── feature_flags.py

stats_webapp.py
└── execution_stats.py
    └── config.py
```

## Arquivos locais

- Entrada: `resouces/inputNotasCorretagem/`
- Saída: `resouces/output/`
- Stats: `resouces/output/stats/execucao_*.json`
- Logs: `resouces/output/logs/`
- Jobs: `resouces/output/jobs/{job_id}/parts/`
- Config: `resouces/application.properties`
- Mapeamentos: `tickerMapping*.properties`

## Integrações

O gerador pode consultar fontes externas via HTTP. Playwright é usado localmente em testes. Não há integração financeira central.
