# Regras: restante do Python (U2)

Fontes: [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`), [histórias](../../../inception/user-stories/stories.md) (`stories`) e [telas](../../../inception/refined-mockups/mockups.md). Valem também as regras da [U1](../../u1-interromper-notas-python/functional-design/rules.md).

```yaml
rules:
  - {id: BR1.1, category: policy, applies_to: leitura de imagem, trigger: envio de imagem, source: FR2.2,
     statement: "A leitura de imagem é um processamento interrompível",
     logic: "SE a imagem for válida ENTÃO criar job do tipo image e ler em segundo plano SENÃO responder 400 sem criar job", violation: "leitura sem botão de interromper"}
  - {id: BR1.2, category: constraint, applies_to: leitura de imagem, trigger: fim da leitura, source: FR2.2,
     statement: "Com parada pedida, a leitura termina e o resultado é descartado",
     logic: "Antes de concluir, chamar o ponto sem volta. SE ele devolver falso ENTÃO terminar cancelled sem resultado", violation: "lançamento de imagem interrompida na tela"}
  - {id: BR1.3, category: policy, applies_to: aba de dividendos, trigger: confirmação e fim da parada, source: FR1.3,
     statement: "A aba de dividendos usa os mesmos botão, confirmação e estados das notas",
     logic: "SE confirmado ENTÃO mostrar Interrompendo até cancelled, depois Interrompido, e restaurar a tabela anterior ou avisar que não há; o arquivo escolhido continua no formulário", violation: "tabela parcial ou anterior sem identificação"}
  - {id: BR1.4, category: policy, applies_to: aba de dividendos, trigger: fim sem parada, source: FR6.2,
     statement: "Imagem sem lançamentos e falha de leitura são mostradas de formas diferentes",
     logic: "SE zero lançamentos ENTÃO 'Nenhum lançamento encontrado na imagem.' SE a leitura falhar ENTÃO 'Não foi possível ler a imagem: <motivo>.'", violation: "falha mostrada como zero lançamentos"}
  - {id: BR2.1, category: constraint, applies_to: todas as rotas de início, trigger: pedido de início, source: FR5.1,
     statement: "Um processamento por vez, inclusive nas rotas que respondem no fim",
     logic: "SE há job ativo ou ação do sistema pendente ENTÃO responder 409 com o motivo e o job_id, se houver", violation: "dois processamentos ao mesmo tempo"}
  - {id: BR2.2, category: policy, applies_to: "/api/process e /api/process-image", trigger: parada, source: FR2.2,
     statement: "As rotas antigas também podem ser interrompidas",
     logic: "Usar o sinal de parada e o ponto sem volta como o fluxo de notas: apagar parciais e não gravar estatística quando parado. Todo caminho (sucesso, 400, 500, exceção) encerra o job como completed, failed ou cancelled. SE interrompido ENTÃO responder 200 com job_id e status cancelled, sem resultado", violation: "rota que fura o gerenciador ou job esquecido que bloqueia os próximos"}
  - {id: BR2.3, category: policy, applies_to: página, trigger: "Processar com job ativo em outra janela do navegador", source: FR5.1,
     statement: "A janela que não sabia do processamento avisa e oferece interromper",
     logic: "Antes de Processar, consultar o processamento atual. SE houver job ativo, ou a resposta for 409 com job_id, ENTÃO passar a acompanhá-lo e aplicar a BR2.4", violation: "erro genérico ou clique sem efeito"}
  - {id: BR2.4, category: policy, applies_to: "abas Notas e Dividendos da página", trigger: "job ativo conhecido pela página", source: FR5.1,
     statement: "As duas abas da página refletem o mesmo processamento",
     logic: "Enquanto o job estiver ativo, nas duas abas: Processar e Limpar desativados, Interromper visível e ligado ao job ativo, Interrompendo quando pedido. A aba do outro tipo mostra o aviso da Tela B. No fim, a aba do tipo do job mostra o resultado, o aviso ou o erro; a outra volta ao que mostrava antes", violation: "aba com Processar ativo ou sem como interromper"}
  - {id: BR3.1, category: policy, applies_to: página, trigger: "clique em Reiniciar ou Encerrar", source: FR4.1,
     statement: "Com processamento ativo, a ação pede confirmação",
     logic: "Consultar o processamento atual. SE houver job ativo ENTÃO abrir a confirmação da Tela D, com foco em Continuar processando SENÃO agir como hoje", violation: "parada sem confirmação"}
  - {id: BR3.2, category: constraint, applies_to: servidor, trigger: "pedido de Reiniciar ou Encerrar", source: FR4.2,
     statement: "O pedido responde na hora, bloqueia inícios, pede a parada e só age sem job ativo",
     logic: "Sob o mesmo lock dos inícios, registrar app_action e limpar app_action_error; pedir a parada do job ativo; responder com interrupting_job (job_id ou nulo); esperar sem prazo em segundo plano; então agir. SE o próprio registro do pedido der erro ENTÃO limpar app_action e responder com o erro", violation: "encerrar com leitura em andamento"}
  - {id: BR3.3, category: policy, applies_to: servidor, trigger: "job em gravação", source: FR2.5,
     statement: "Gravação em andamento termina antes da ação",
     logic: "SE o pedido de parada for recusado por phase writing ENTÃO esperar o job concluir e então agir", violation: "planilha cortada"}
  - {id: BR3.4, category: policy, applies_to: servidor, trigger: "parada com sobra de arquivo", source: FR4.2,
     statement: "Sobra de arquivo parcial não impede a ação",
     logic: "SE o job terminou cancelled com aviso de sobra ENTÃO registrar o caminho no log e agir (resposta A desta etapa)", violation: "aplicação presa por um arquivo"}
  - {id: BR3.5, category: policy, applies_to: servidor, trigger: "falha da interrupção ou do reinício", source: FR4.2,
     statement: "Se a interrupção falhar, a aplicação não age e informa",
     logic: "Erro na leitura do arquivo depois do pedido continua terminando em cancelled (BR3.3 da U1), e arquivo que não se apaga também (BR2.3 da U1). Falha da interrupção é só uma exceção inesperada no encerramento da parada (limpeza ou mudança de estado), ou a thread do job acabar sem status final. A thread do job captura os dois casos e chama falhar a parada (job_id, motivo), a única operação que leva cancelling para failed; isto altera a BR3.5 da U1. SE o job terminar failed depois do pedido, ou o processo auxiliar não puder ser criado, ENTÃO limpar app_action, preencher app_action_error, registrar no log e voltar a aceitar inícios", violation: "job preso em cancelling ou ação apesar da falha"}
  - {id: BR3.6, category: constraint, applies_to: servidor, trigger: "segunda ação com uma pendente", source: FR4.2,
     statement: "A primeira ação vale",
     logic: "SE a mesma ação ENTÃO responder como a primeira SENÃO responder 409 informando a pendente", violation: "duas ações disputando o processo"}
  - {id: BR3.7, category: policy, applies_to: página, trigger: "resposta de Reiniciar ou Encerrar, ou app_action visto no processamento atual", source: FR4.2,
     statement: "A página só anuncia o fim da ação quando ele acontece",
     logic: "Durante a espera, desativar Processar, Limpar, Interromper, Reiniciar e Encerrar, e mostrar Interrompendo se houver interrupting_job. Consultar o processamento atual sem prazo. SE surgir app_action_error ENTÃO mostrar 'Não foi possível reiniciar (encerrar). Veja o log.' e reativar os controles. Reinício: o prazo da nova instância só começa quando o servidor para de responder, e o sucesso é um boot_id diferente. Encerramento: só quando o servidor para de responder anunciar o servidor finalizado e fechar a janela", violation: "sucesso anunciado com a leitura em andamento, ou tempo esgotado durante a parada"}
  - {id: BR3.8, category: constraint, applies_to: servidor Python, trigger: reinício, source: FR4.4,
     statement: "O processo auxiliar vigia a porta do servidor",
     logic: "A porta padrão do servidor e a do reinício vêm do mesmo valor, 8010", violation: "reinício que não sobe"}
  - {id: BR3.9, category: policy, applies_to: página, trigger: "nova instância", source: FR4.5,
     statement: "Depois de reiniciar, a tela começa vazia",
     logic: "Recarregar a página; jobs ficam só em memória e as planilhas continuam na pasta de saída", violation: "resultado antigo na tela"}
  - {id: BR4.1, category: policy, applies_to: página, trigger: "abrir ou recarregar", source: FR5.2,
     statement: "Com processamento ativo, a página volta a acompanhá-lo",
     logic: "Consultar o processamento atual. SE app_action tiver valor ENTÃO mostrar Reiniciando ou Encerrando e aplicar a BR3.7 SENÃO SE houver job ativo ENTÃO abrir a aba do tipo dele, mostrar o andamento e o botão (desativado se cancelling) SENÃO abrir vazia. Um 409 sem job_id também leva a consultar o processamento atual", violation: "processamento sem controle na tela"}
  - {id: BR4.2, category: policy, applies_to: página, trigger: "fim de um job recuperado", source: FR5.2,
     statement: "A página recuperada mostra o fim, sem a tabela anterior",
     logic: "SE completed ENTÃO mostrar o resultado e o download SE cancelled ENTÃO mostrar o aviso SE failed ENTÃO mostrar o erro", violation: "andamento que nunca termina"}
  - {id: BR5.1, category: constraint, applies_to: modo demonstração, trigger: "arquivo de demonstração de interrupção", source: FR7.1,
     statement: "A imagem de demonstração dura o bastante para ser interrompida",
     logic: "SE modo demo e arquivo e2e_interrupt ENTÃO manter em andamento até a parada ou o prazo da demonstração", violation: "botão que não dá para testar nem fotografar"}
```

| Grupo | Assunto |
|---|---|
| BR1 | Dividendos |
| BR2 | Um processamento por vez |
| BR3 | Reiniciar e Encerrar |
| BR4 | Recarregar |
| BR5 | Demonstração |

Acréscimos registrados em [contract-summary.md](../../../inception/contract-design/contract-summary.md): o 409 da segunda ação do sistema (BR3.6), a operação de falhar a parada e a passagem de cancelling para failed (BR3.5).
