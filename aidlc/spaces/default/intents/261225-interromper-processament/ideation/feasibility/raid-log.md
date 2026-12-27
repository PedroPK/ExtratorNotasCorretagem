# Riscos, premissas, problemas e dependências

Fonte: [intenção aprovada](../intent-capture/intent-statement.md), [respostas de viabilidade](feasibility-questions.md) e [avaliação de viabilidade](feasibility-assessment.md).

| Tipo | Registro | Encaminhamento |
|---|---|---|
| Risco | Uma solicitação de cancelamento pode não interromper imediatamente toda atividade em andamento. | Investigar e testar cada ação nas duas versões. |
| Risco | Interromper durante a gravação pode afetar resultados anteriores ou deixar resultados parciais. | Avaliar proteção dos resultados e testar a interrupção durante a gravação. |
| Risco | As versões podem divergir no comportamento entre Windows, Mac e Linux. | Verificar recursos existentes e testar os sistemas disponíveis; registrar lacunas. |
| Problema conhecido | A documentação informa que o reinício Rust ainda não reinicia o processo e que o OCR de dividendos usa mecanismo do Windows. | Verificar impacto sobre a funcionalidade solicitada e registrar limitações. |
| Dependência | A validação completa entre sistemas depende de ambientes de teste para Windows, Mac e Linux. | Identificar ambientes disponíveis antes de declarar cobertura multiplataforma. |
| Questão em aberto | Não foi definido tempo máximo para a interrupção. | Definir critérios verificáveis nas etapas de requisitos e testes. |
