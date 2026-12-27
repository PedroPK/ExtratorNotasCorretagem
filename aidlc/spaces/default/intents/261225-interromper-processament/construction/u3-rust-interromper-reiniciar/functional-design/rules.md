# Regras: interromper, reiniciar e encerrar em Rust (U3)

Fontes: [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`), [histórias](../../../inception/user-stories/stories.md) (`stories`) e [telas](../../../inception/refined-mockups/mockups.md). O comportamento é o das regras da [U1](../../u1-interromper-notas-python/functional-design/rules.md) e da [U2](../../u2-python-restante/functional-design/rules.md), e o contrato é o C1.

```yaml
rules:
  - {id: BR1.1, category: policy, applies_to: página Rust, trigger: uso da página, source: FR1.1,
     statement: "A página Rust é a mesma da versão Python",
     logic: "rust/assets/notes.html recebe o HTML, o CSS e o JavaScript atuais da página de src/webapp.py, mantendo os dois marcadores que o Rust substitui. Assim valem as regras de página da U1 e da U2: botão, confirmação, estados, resultado anterior, abas, recarga e espera do reinício", violation: "as duas versões se comportarem de forma diferente"}
  - {id: BR1.2, category: constraint, applies_to: servidor, trigger: rotas, source: FR1.2,
     statement: "O servidor Rust cumpre o contrato C1 inteiro",
     logic: "Mesmas rotas, campos, estados e códigos, incluindo start de imagem, processamento atual, accepted no cancelamento, kind, phase e o 409", violation: "página sem resposta esperada"}
  - {id: BR2.1, category: constraint, applies_to: leitura de notas, trigger: antes de iniciar cada arquivo, source: FR2.1,
     statement: "Com parada pedida, nenhum arquivo novo é iniciado",
     logic: "Sequencial: testar o sinal antes de cada arquivo. Paralelo: cada worker testa o sinal antes de pegar o próximo", violation: "arquivo novo depois do pedido"}
  - {id: BR2.2, category: constraint, applies_to: job, trigger: fim da leitura, source: FR2.3,
     statement: "Ponto sem volta antes de estatística, planilha e conclusão",
     logic: "Sob o mesmo lock do pedido. SE recusado por parada ENTÃO não gravar estatística nem planilha, apagar os parciais e temporários do job (nunca a pasta de entrada) e terminar cancelled, com aviso do caminho que sobrar. A linha de comando não muda", violation: "saída de um processamento interrompido"}
  - {id: BR2.3, category: policy, applies_to: job, trigger: pedido de parada, source: FR2.5,
     statement: "Pedido tarde demais não muda o job",
     logic: "SE phase writing, completed ou failed ENTÃO accepted falso. SE cancelling ou cancelled ENTÃO accepted verdadeiro. Erro de leitura depois do pedido termina cancelled", violation: "planilha cortada"}
  - {id: BR2.4, category: policy, applies_to: leitura de imagem, trigger: fim da leitura, source: FR2.2,
     statement: "A imagem em leitura termina e o resultado é descartado",
     logic: "Criar job do tipo image, ler fora do laço do servidor, chamar o ponto sem volta antes de concluir", violation: "lançamento de imagem interrompida"}
  - {id: BR3.1, category: constraint, applies_to: rotas de início, trigger: pedido de início, source: FR5.1,
     statement: "Um processamento por vez, inclusive nas rotas que respondem no fim",
     logic: "SE há job ativo ou ação pendente ENTÃO 409. Todo caminho encerra o job, inclusive erro, pânico e thread que não inicia", violation: "dois processamentos ou job preso"}
  - {id: BR3.2, category: policy, applies_to: rotas antigas, trigger: parada, source: FR2.2,
     statement: "/api/process e /api/process-image também podem ser interrompidas",
     logic: "Passam pelo gerenciador e respondem job_id com status cancelled quando interrompidas, sem travar o servidor enquanto leem", violation: "rota que fura o gerenciador"}
  - {id: BR4.1, category: constraint, applies_to: servidor, trigger: "Reiniciar ou Encerrar", source: FR4.2,
     statement: "Responde na hora, bloqueia inícios, pede a parada e só age sem job ativo",
     logic: "Como nas regras de sistema da U2: interrupting_job, espera sem prazo, gravação termina antes, sobra de arquivo não impede, falha não age e preenche app_action_error, segunda ação diferente recebe 409", violation: "processo encerrado com leitura em andamento"}
  - {id: BR4.2, category: constraint, applies_to: servidor, trigger: reinício, source: FR4.3,
     statement: "O reinício sobe de fato uma nova instância",
     logic: "Mac e Linux: substituir o processo pelo mesmo executável e argumentos, sem abrir navegador. Windows: criar o novo processo e encerrar o atual; a nova instância tenta a porta por alguns segundos. SE não for possível criar ENTÃO não encerrar e informar", violation: "reinício que só responde"}
  - {id: BR4.3, category: policy, applies_to: servidor, trigger: reinício concluído, source: FR4.5,
     statement: "Depois de reiniciar, a tela começa vazia",
     logic: "boot_id novo, jobs só em memória, planilhas preservadas", violation: "resultado antigo na tela"}
  - {id: BR5.1, category: validation, applies_to: envio de arquivos, trigger: nome recebido, source: NFR7,
     statement: "O nome do arquivo enviado não escolhe a pasta de destino",
     logic: "Usar só o último componente do nome; recusar nome vazio ou de pasta", violation: "escrita fora da pasta temporária"}
  - {id: BR5.2, category: calculation, applies_to: dividendos, trigger: ordenação, source: FR6.1,
     statement: "Dividendos são ordenados pela data, como no Python",
     logic: "Comparar ano, mês e dia, não o texto dd/mm/aaaa", violation: "ordem diferente entre as versões"}
  - {id: BR5.3, category: constraint, applies_to: modo demonstração, trigger: "arquivo e2e_interrupt", source: FR7.1,
     statement: "O processamento de demonstração pode ser interrompido",
     logic: "SE modo demo e nome e2e_interrupt ENTÃO manter em andamento até a parada ou o prazo", violation: "botão que não dá para testar"}
```

| Grupo | Assunto |
|---|---|
| BR1 | Página e contrato |
| BR2 | Como a parada acontece |
| BR3 | Um por vez |
| BR4 | Reiniciar e Encerrar |
| BR5 | Entrada, ordenação e demonstração |
