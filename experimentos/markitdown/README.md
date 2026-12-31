# Experimento: ler as notas com o MarkItDown

Compara três formas de ler as mesmas notas de corretagem:

- **atual:** o extrator de `src/`, sem alteração;
- **candidato:** o PDF vira Markdown pelo MarkItDown, e as operações saem desse Markdown;
- **controle:** o mesmo leitor de linhas do candidato, sobre o texto do pdfplumber, sem MarkItDown.

A especificação e os critérios de decisão estão em `docs/vmodel/261229-experimento-markitdown/`.

## Preparar

Na raiz do repositório, com um ambiente separado do extrator:

```powershell
python -m venv tmp/venv-markitdown
tmp/venv-markitdown/Scripts/python -m pip install -r experimentos/markitdown/requirements.txt
```

## Executar

```powershell
tmp/venv-markitdown/Scripts/python experimentos/markitdown/executar.py <pasta ou zip>
```

Para notas com senha, defina `EXPERIMENTO_PDF_SENHA` no terminal. Sem ela, vale a senha da configuração do extrator. Não escreva a senha em arquivo versionado.

O processamento é local. Os resultados ficam em `tmp/experimento-markitdown/`, que o git ignora:

- `notas.csv` e `divergencias.csv` têm dados das suas notas. Não os versione.
- `resumo.md` tem só totais.

## Conferir as divergências

Abra `divergencias.csv` e compare cada linha com o PDF e a página indicados. Preencha a coluna `correto` com `atual`, `candidato` ou `nenhum` e execute de novo. As respostas são mantidas, e o resumo passa a mostrar a decisão.

## Limitação conhecida

Quando nenhuma página parece um formulário em colunas, o MarkItDown usa outro motor (pdfminer), que pode entregar a data depois das operações. Nesse caso, o leitor perde operações ou usa a data da página anterior.

## Testes

```powershell
tmp/venv-markitdown/Scripts/python -m pytest experimentos/markitdown/tests --basetemp=tmp/pytest-exp
```

## Apagar

Remova `experimentos/markitdown/`, `tmp/venv-markitdown/` e `tmp/experimento-markitdown/`. Nada em `src/` depende deles.
