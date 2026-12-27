# Riscos e motivo da ordem

## Motivo da ordem

Primeiro a fatia fina de ponta a ponta (U1), depois Python antes de Rust, como pedem os `requirements` e as práticas (`team-practices`). Não se usa pontuação formal. O maior risco é antecipado com um teste rápido, sem mudar a ordem. A U3 passa a depender da U2 (`unit-of-work-dependency`).

Alternativas rejeitadas: construir a U4 logo após a U1 (quebra o "Python primeiro"); agrupar as partes em três Bolts (rodadas grandes e risco descoberto tarde); paralelo entre Python e Rust (o contrato ainda não foi provado em código).

## Riscos

| Risco | Efeito | O que fazer |
|---|---|---|
| Biblioteca de leitura de imagem não funcionar | U4 inviável | Teste rápido após a U1; se falhar, parar e decidir |
| Parada no modo paralelo | Arquivos novos iniciados | Provar na U1 com barreiras e leitura simulada |
| Comportamento diferente entre Python e Rust | Retrabalho | Contrato único e testes separados por versão |
| Windows e Linux só verificados tarde | Falhas no fim | Automação na etapa de CI e teste à mão antes do pull request |
| `scripts/run_tests.sh` indica sucesso com falhas | Falsa prova | Rodar os testes direto |
| Senha ainda na configuração do `main` | Exposição | Primeira tarefa da U5; o histórico não é alterado |
| Ferramentas de teste não instaladas neste computador | Nada verificável | Primeira tarefa da U1 |
