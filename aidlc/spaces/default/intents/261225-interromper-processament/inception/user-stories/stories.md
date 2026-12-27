# Histórias de usuário: interromper o processamento

Fontes: [requisitos](../requirements-analysis/requirements.md), [personas](personas.md), [respostas desta etapa](user-stories-questions.md), `business-overview`, `component-inventory` e [práticas do projeto](../practices-discovery/team-practices.md) (`team-practices`).

Todas as histórias usam a persona P1. Salvo indicação contrária, os critérios valem para as versões Python e Rust e são verificados nas duas.

## Grupo 1. Interromper e recomeçar

### US1.1 Interromper uma leitura de notas

Como quem processa notas, quero interromper a leitura em andamento, para não esperar o fim de um lote que não quero mais.

Prioridade: Must Have. Dependências: nenhuma. É a primeira fatia de ponta a ponta, em Python.

- **AC1.1.1** Dado um processamento de notas em andamento, quando olho a aba, então há o botão **Interromper processamento** ao lado do de processar; sem processamento, ele não aparece.
- **AC1.1.2** Dado o botão clicado, quando a pergunta de confirmação está aberta, então o processamento continua, o foco começa em **Continuar processando** e Esc equivale a essa opção.
- **AC1.1.3** Dado que confirmei, quando o arquivo em leitura termina, então nenhum outro é iniciado (no modo paralelo, terminam só os já em leitura), e a tela mostra "Interrompendo" até a parada e só depois "Interrompido".
- **AC1.1.4** Dado um processamento interrompido, quando ele para, então não há planilha nova, nem registro nas estatísticas, nem parciais ou temporários dele, e os arquivos anteriores não mudam.
- **AC1.1.5** Dado que o pedido de interrupção falhou, quando a tela recebe a falha, então informa que o processamento continua e permite tentar de novo.
- **AC1.1.6** Dado que o processamento terminou com a pergunta aberta, quando isso acontece, então a pergunta se fecha e o resultado completo é mostrado.
- **AC1.1.7** Dado que a planilha final já está sendo gravada, quando confirmo, então o resultado concluído é mostrado com o aviso "O processamento terminou antes de ser interrompido".

### US1.2 Interromper uma leitura de imagem de dividendos

Como quem processa extratos, quero interromper a leitura de uma imagem, para descartar um envio errado.

Prioridade: Must Have. Dependências: nenhuma.

- **AC1.2.1** Dada uma leitura de imagem em andamento, quando confirmo a interrupção, então a tela fica em "Interrompendo" até a imagem terminar de ser lida, e o resultado é descartado.
- **AC1.2.2** Dada a interrupção concluída, quando vejo a aba, então nenhum lançamento da imagem interrompida aparece.

### US1.3 Recomeçar depois de interromper

Como quem interrompeu um processamento, quero voltar ao ponto anterior e começar outro, para continuar o trabalho.

Prioridade: Must Have. Dependências: US1.1.

- **AC1.3.1** Dada uma tabela anterior na tela quando o processamento começou, quando ele é interrompido, então ela volta com totais e link de download, identificada como resultado anterior.
- **AC1.3.2** Dado que não havia resultado anterior, quando interrompo, então a tela informa que não há.
- **AC1.3.3** Dada a interrupção, quando vejo o formulário, então filtros e arquivos continuam preenchidos.
- **AC1.3.4** Dada a interrupção concluída, quando processo de novo, então o novo processamento começa e termina normalmente.

## Grupo 2. Reiniciar e encerrar

### US2.1 Reiniciar com um processamento em andamento

Como quem quer a aplicação limpa, quero reiniciar mesmo com um processamento rodando, para não esperar o fim.

Prioridade: Must Have. Dependências: US1.1.

- **AC2.1.1** Dado um processamento em andamento, quando clico em Reiniciar, então a tela avisa e pede confirmação; sem processamento, funciona como hoje.
- **AC2.1.2** Dado que confirmei, quando o arquivo em leitura termina, então o processamento para (como em AC1.1.4) e só depois a aplicação reinicia.
- **AC2.1.3** Dado o reinício na versão Rust, quando ele termina, então há uma nova instância respondendo.
- **AC2.1.4** Dado o servidor Python sem `--port`, quando reinicio, então o processo auxiliar vigia a porta 8010, a mesma do servidor.
- **AC2.1.5** Dado que a interrupção falhou, quando a falha chega, então o reinício não prossegue e a falha aparece na tela e no log.
- **AC2.1.6** Dado que já confirmei e a planilha estava sendo gravada, quando ela termina, então o reinício segue.
- **AC2.1.7** Dado o reinício concluído, quando abro a tela, então ela está vazia e as planilhas já gravadas continuam disponíveis.

### US2.2 Encerrar com um processamento em andamento

Como quem terminou o trabalho, quero encerrar mesmo com um processamento rodando, para fechar a aplicação.

Prioridade: Must Have. Dependências: US1.1.

- **AC2.2.1** Dado um processamento em andamento, quando clico em Encerrar, então a tela avisa e pede confirmação; sem processamento, funciona como hoje.
- **AC2.2.2** Dado que confirmei, quando o arquivo em leitura termina, então o processamento para (como em AC1.1.4) e a aplicação encerra sem deixar atividade.
- **AC2.2.3** Dado que a interrupção falhou, quando a falha chega, então a aplicação não encerra e a falha aparece na tela e no log.
- **AC2.2.4** Dado que já confirmei e a planilha estava sendo gravada, quando ela termina, então o encerramento segue.

## Grupo 3. Controle do processamento

### US3.1 Um processamento por vez

Como quem usa as duas abas, quero um processamento por vez, para saber o que cada botão interrompe.

Prioridade: Must Have. Dependências: nenhuma.

- **AC3.1.1** Dado um processamento em uma aba, quando tento iniciar outro, então o servidor recusa e a outra aba avisa que há um em andamento.

### US3.2 Recuperar o controle ao recarregar

Como quem recarregou a página, quero ver o andamento de novo, para poder interromper.

Prioridade: Must Have. Dependências: US1.1.

- **AC3.2.1** Dado um processamento em andamento, quando recarrego ou abro outra janela, então vejo o andamento e o botão de interromper.
- **AC3.2.2** Dada a página recarregada, quando o processamento termina ou é interrompido, então vejo o resultado ou o aviso; a tabela anterior não volta e a planilha já gravada continua para baixar.

## Grupo 4. Dividendos no Mac e no Linux

### US4.1 Ler imagens de dividendos na versão Rust

Como quem usa Mac ou Linux, quero ler imagens de dividendos na versão Rust, para não depender do Windows.

Prioridade: Must Have. Dependências: nenhuma.

- **AC4.1.1** Dadas `image 01.png` e `image 02.png`, quando leio na versão Rust no Mac ou no Linux, então os lançamentos (datas, ativos e valores) são iguais aos da versão Python.
- **AC4.1.2** Dado que a leitura não pode ser feita, quando ela falha, então a tela informa o motivo em vez de concluir com zero registros.

## Grupo 5. Cuidados da entrega

### US5.1 Senha fora do repositório

Como quem mantém o projeto, quero que a senha de PDF não seja versionada, para não publicá-la de novo.

Prioridade: Must Have. Dependências: nenhuma.

- **AC5.1.1** Dado o branch pronto para o pull request, quando procuro a senha nos arquivos versionados, então não a encontro, e `pdf.password` em `application.properties` está vazio.
- **AC5.1.2** Dados os três scripts de `src/validations/`, quando rodam, então usam a senha da configuração.

### US5.2 Documentar e versionar

Como quem usa a aplicação, quero saber o que os botões fazem, para usá-los com confiança.

Prioridade: Must Have. Dependências: US1.1, US2.1 e US2.2.

- **AC5.2.1** Dada a entrega, quando leio `CHANGELOG.md`, `README.md` e `docs/QUICKSTART.md`, então o botão novo, Reiniciar e Encerrar estão explicados.
- **AC5.2.2** Dado o modo demo, quando gero os screenshots em `docs/img/`, então há imagens do botão durante um processamento.
- **AC5.2.3** Dada a versão pronta, quando ela entra no `main`, então há registro no changelog e uma tag do git.

## Notas INVEST

Cada história pode ser verificada sozinha e entrega algo observável. US1.3, US2.1, US2.2 e US3.2 dependem de US1.1, que é a primeira fatia. US4.1 é a maior e pode ser dividida no desenho.
