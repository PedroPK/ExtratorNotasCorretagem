# Instruções de teste

## Configuração

Usar pytest e a configuração existente em `pytest.ini`; os testes de interação usam o Playwright já adotado pelo projeto. Verificar a disponibilidade do navegador antes dos testes e explicitar qualquer impedimento. Não alterar limiares de cobertura.

## Comandos

Executar na raiz do projeto:

```powershell
python -m pytest tests\test_webapp.py
```

```powershell
python -m pytest tests\e2e\test_notes_table.py
```

O segundo arquivo será criado para as interações novas. O teste de API deve cobrir mais de 400 operações; os testes de interface devem verificar filtros combinados, navegação, ajuste e validação da quantidade, cópia filtrada entre páginas, cópia integral, cabeçalhos, estados vazios e falha de clipboard.

## Cobertura e isolamento

Estratégia Minimal: pelo menos um teste verificável por requisito FR1–FR6 e NFR1–NFR2, com caminho feliz por componente; o escopo express também exige preservar a suíte existente. Usar dados sintéticos e substituir processamento de PDF e área de transferência onde apropriado. Nenhum novo piso percentual está definido para esta alteração.
