# Intenção: interromper o processamento

## Problema

O usuário precisa interromper um processamento em andamento e iniciar outro sem esperar sua conclusão normal. As ações de reiniciar e encerrar a aplicação também devem interromper o processamento em andamento. [desc] [Q1]

## Público beneficiado

Pessoas que usam as versões Python e Rust para processar notas de corretagem. [Q3]

## Resultado verificável

- Um processamento em andamento pode ser interrompido e outro pode ser iniciado sem esperar sua conclusão normal. [Q1]
- Os resultados parciais do processamento interrompido são descartados e os resultados anteriores são mantidos. [Q2]
- Testes devem demonstrar que um processamento em andamento é efetivamente interrompido. [desc]

## Motivação

A iniciativa decorre do pedido de controlar a interrupção do processamento; não foi informado prazo ou motivo adicional. [desc] [Q5]

## Initial Scope Signal

- Plano escolhido para o trabalho: `feature` (workflow-selected). [scope]
- A solicitação abrange as versões Python e Rust, um botão para interromper o processamento, a interrupção ao reiniciar ou encerrar, testes, changelog e documentação com screenshots e explicação do botão. [desc]
- Nenhuma exclusão adicional foi identificada para a primeira versão. [Q7]

## Assumptions & Open Questions

None.
