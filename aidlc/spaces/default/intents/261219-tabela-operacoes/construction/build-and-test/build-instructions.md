# Instruções de build e testes

Execute os comandos na raiz do projeto, em ambiente Python com as dependências já instaladas conforme `resouces/requirements.txt`, além de pytest e Playwright com Chromium para o teste de navegador.

```powershell
python -m py_compile src\webapp.py
```

```powershell
python -m pytest tests\test_webapp.py
```

```powershell
python -m pytest tests\e2e\test_notes_table.py
```

Para a suíte existente, execute `python -m pytest tests -m "not e2e"`. Os testes E2E existentes que criam screenshots em `docs/img` não devem sobrescrever arquivos pessoais sem autorização.

Se uma dependência ou navegador estiver ausente, registre a falha e consulte as instruções de instalação do projeto. Não altere limiares de cobertura.
