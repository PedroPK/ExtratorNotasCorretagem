# Regras: interromper notas (U1)

Fontes: [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`) e [histórias](../../../inception/user-stories/stories.md) (`stories`).

```yaml
rules:
  - {id: BR1.1, category: policy, applies_to: página, trigger: "mudança de estado", source: FR1.1,
     statement: "O botão Interromper processamento só aparece com processamento ativo",
     logic: "SE há job ativo ENTÃO mostrar ao lado do de processar SENÃO esconder", violation: "botão sem efeito não pode existir"}
  - {id: BR1.2, category: policy, applies_to: página, trigger: clique no botão, source: FR1.2,
     statement: "A interrupção pede confirmação e o processamento continua enquanto a pergunta está aberta",
     logic: "SE clicado ENTÃO abrir diálogo na própria página, com foco em Continuar processando; Esc equivale a continuar. SE o job terminar ENTÃO fechar o diálogo e mostrar o resultado", violation: "nenhum pedido é enviado sem confirmação"}
  - {id: BR1.3, category: policy, applies_to: página, trigger: confirmação, source: FR1.3,
     statement: "Interrompendo até a parada de fato; Interrompido só depois",
     logic: "SE confirmado ENTÃO enviar um pedido, desativar o botão e consultar até um status final (cancelled, completed ou failed)", violation: "nunca anunciar Interrompido antes de status cancelled"}
  - {id: BR1.4, category: policy, applies_to: página, trigger: falha do pedido, source: FR1.4,
     statement: "Falha no pedido é mostrada e permite tentar de novo",
     logic: "SE o pedido falhar ENTÃO avisar que o processamento continua, reativar o botão e registrar no console", violation: "falha silenciosa"}
  - {id: BR2.1, category: constraint, applies_to: leitura de notas, trigger: antes de iniciar cada arquivo, source: FR2.1,
     statement: "Com parada pedida, nenhum arquivo novo é iniciado",
     logic: "No sequencial, consultar o sinal antes de cada arquivo. No paralelo, só entregar um arquivo a um worker quando ele ficar livre, consultando o sinal antes; nunca enfileirar todos", violation: "arquivo iniciado depois do pedido é defeito"}
  - {id: BR2.2, category: policy, applies_to: job parado, trigger: fim da leitura com parada pedida, source: FR2.3,
     statement: "Um job interrompido não exporta, não mostra resultado e não grava estatística",
     logic: "SE parada pedida ENTÃO não escrever o arquivo de estatísticas, não exportar, result nulo", violation: "planilha ou estatística de job parado é defeito"}
  - {id: BR2.3, category: constraint, applies_to: job parado, trigger: antes de concluir a parada, source: FR2.3,
     statement: "Parciais e temporários do job são apagados antes de o status virar cancelled",
     logic: "O dono da limpeza é o gerenciador: ele passa o job_id à leitura, que o usa na pasta de parciais, e antes de finish apaga a pasta do job inteira e a pasta temporária de envio; nunca apaga a pasta de entrada do usuário. SE a remoção falhar (sem ignorar o erro) ENTÃO status cancelled mesmo assim, com message 'Interrompido. Não foi possível apagar: <caminho>' na tela e no log", violation: "sobra de arquivos sem aviso"}
  - {id: BR2.4, category: constraint, applies_to: arquivos anteriores, trigger: qualquer parada, source: FR2.4,
     statement: "Planilhas e resultados anteriores não mudam", logic: "A parada só apaga o que o próprio job criou", violation: defeito}
  - {id: BR3.1, category: policy, applies_to: gerenciador, trigger: "antes de gravar estatística, planilha ou concluir", source: FR2.5,
     statement: "Existe um único ponto sem volta, idempotente, por onde todo job passa antes de concluir",
     logic: "begin_commit sob o lock: SE parada pedida ENTÃO falso SENÃO phase=writing e verdadeiro. É chamado em quatro lugares: pela leitura antes de gravar a estatística, no caminho normal e no caminho de erro (nas duas leituras); imediatamente antes de exportar a planilha; e antes de completed, inclusive sem registros. SE falso ENTÃO não filtrar, não exportar, não gravar estatística, result nulo e status cancelled", violation: "pedido aceito que termina como completed ou deixa planilha ou estatística"}
  - {id: BR3.2, category: policy, applies_to: pedido de interrupção, trigger: POST cancel, source: FR2.5,
     statement: "A resposta depende do estado",
     logic: "queued ou running/processing: accepted verdadeiro, cancelling. cancelling ou cancelled: accepted verdadeiro, status atual. running/writing, completed ou failed: accepted falso, status atual. Job desconhecido: 404", violation: "mensagem errada ao usuário"}
  - {id: BR3.3, category: policy, applies_to: gerenciador, trigger: erro depois de pedido aceito, source: NFR7,
     statement: "Se a leitura falhar depois de um pedido aceito, o job termina cancelled",
     logic: "finish decide sob o mesmo lock do sinal: SE a parada foi pedida e o ponto sem volta não foi passado ENTÃO registrar o erro no log, limpar e status cancelled, mesmo que o chamador informe failed", violation: "status failed para quem pediu a parada"}
  - {id: BR3.5, category: constraint, applies_to: gerenciador, trigger: mudança de estado, source: FR1.3,
     statement: "O estado só muda pelas operações do gerenciador, e de cancelling só se vai para cancelled",
     logic: "mark_running só passa de queued para running; update_progress não altera o status; um job cancelado ainda na fila não inicia a leitura", violation: "pedido desfeito por gravação de status running"}
  - {id: BR3.4, category: constraint, applies_to: gerenciador, trigger: novo início, source: FR5.1,
     statement: "Só um job ativo", logic: "SE há job ativo ENTÃO recusar com 409", violation: "dois jobs ativos"}
  - {id: BR4.1, category: policy, applies_to: página, trigger: status cancelled, source: FR3.1,
     statement: "A tabela anterior volta, identificada como resultado anterior; sem anterior, a tela diz que não há",
     logic: "Guardar o resultado exibido antes de limpar; SE cancelled ENTÃO restaurar com totais e download SENÃO informar que não há", violation: "resultado anterior perdido"}
  - {id: BR4.2, category: constraint, applies_to: formulário, trigger: status cancelled, source: FR3.2,
     statement: "Filtros e arquivos selecionados continuam preenchidos", logic: "Não limpar o formulário", violation: defeito}
  - {id: BR4.3, category: policy, applies_to: página e gerenciador, trigger: após cancelled, source: FR3.3,
     statement: "Um novo processamento começa e termina normalmente", logic: "Reativar os botões e limpar o job ativo da página", violation: defeito}
  - {id: BR4.4, category: policy, applies_to: página, trigger: "accepted falso ou completed após pedido", source: FR2.5,
     statement: "Pedido tarde demais mostra o resultado com o aviso",
     logic: "Continuar consultando; SE completed ENTÃO mostrar o resultado e 'O processamento terminou antes de ser interrompido'", violation: "aviso ausente ou resultado antes da hora"}
  - {id: BR4.6, category: policy, applies_to: página, trigger: "status failed, falha de consulta ou 404", source: NFR7,
     statement: "Falha do job e perda de contato têm saída na tela",
     logic: "SE failed ENTÃO mostrar a falha (nunca 'terminou antes'). SE a consulta falhar ENTÃO mostrar 'Sem contato com a aplicação. Tentando de novo...' e repetir a cada 700 ms sem anunciar resultado. SE 404 ENTÃO mostrar 'A aplicação foi reiniciada e este processamento não existe mais', reativar os botões e encerrar a consulta", violation: "tela presa em Interrompendo"}
  - {id: BR4.5, category: constraint, applies_to: linha de comando, trigger: Ctrl+C, source: FR2.3,
     statement: "A linha de comando continua como hoje", logic: "Só a parada pedida pela web suprime exportação, estatística e parciais", violation: "mudança de comportamento no terminal"}
```

## Resumo

| Grupo | Assunto |
|---|---|
| BR1 | Botão, confirmação e estados |
| BR2 | Como a leitura para e o que não sobra |
| BR3 | Ponto sem volta, respostas e um por vez |
| BR4 | Depois da parada |
