# Perguntas sobre os requisitos

## Contexto

O [escopo](../../ideation/scope-definition/scope-document.md) e o [registro de decisões](../../ideation/approval-handoff/decision-log.md) já definem o que será feito e deixaram alguns pontos para esta etapa. Estas perguntas tratam só deles. O código foi lido, mas nada foi executado; nenhum tempo de processamento foi medido.

A opção marcada como sugerida é uma recomendação; escolha a que preferir.

Se você não disser o contrário, os requisitos vão assumir que:

- filtros e arquivos selecionados continuam preenchidos depois de interromper;
- a tabela que volta é a que estava na tela quando o processamento interrompido começou, com seus totais e o link para baixar a planilha;
- os textos e o estado de cada botão são definidos na etapa de telas detalhadas.

## Q1. Em quanto tempo o processamento deve parar depois da confirmação?

Hoje a menor parte que dá para interromper é um PDF inteiro. Passado o limite, a tela avisa que a parada está demorando e continua tentando.

A. Até 5 segundos. (sugerida: a espera é curta, mas pode ser preciso parar no meio de um PDF)
B. Até 15 segundos.
C. Sem limite: termina o arquivo atual e para. (mais simples, mas um PDF grande pode demorar)
X. Other (please specify)

[Answer]: C

## Q2. O que interromper significa na leitura de uma imagem de dividendos?

Essa leitura é uma operação única, sem ponto de parada no meio.

A. A leitura para de verdade, no mesmo prazo da Q1. (sugerida: cumpre o pedido de interromper "de fato"; exige mudar a forma de executar a leitura)
B. A tela é liberada na hora e o resultado é descartado, mas a leitura termina sozinha em segundo plano. (menos trabalho; o computador segue ocupado por mais algum tempo)
X. Other (please specify)

[Answer]: A

## Q3. Esta entrega deve completar o botão Reiniciar da versão Rust?

Hoje ele responde que vai reiniciar, mas a aplicação não reinicia.

A. Sim: interrompe o processamento e reinicia de verdade, como na versão Python. (sugerida: sem isso, o botão não faz o que promete)
B. Não: só interrompe o processamento e informa que é preciso reiniciar à mão.
X. Other (please specify)

[Answer]: A

## Q4. O que fazer com a leitura de imagens de dividendos da versão Rust no Mac e no Linux?

Ela só funciona no Windows. Nos outros dois, termina sem erro e com zero registros.

A. Mostrar uma mensagem clara de que não está disponível nesse sistema. (sugerida: evita confundir com uma imagem sem dados, com pouco trabalho)
B. Fazer a leitura funcionar também no Mac e no Linux. (aumenta bastante a entrega)
C. Deixar como está.
X. Other (please specify)

[Answer]: B

## Q5. Notas e dividendos podem ser processados ao mesmo tempo?

Hoje podem, mas quando um termina a tela perde o controle do outro.

A. Não: um processamento por vez na aplicação. A outra aba avisa que há um em andamento. (sugerida: fica claro o que cada botão interrompe)
B. Sim: cada aba controla e interrompe só o seu. Reiniciar e Encerrar interrompem os dois.
X. Other (please specify)

[Answer]: A

## Q6. Se a página for recarregada durante um processamento, o que deve acontecer?

Hoje o processamento continua, mas a tela não o mostra mais e não haveria como interrompê-lo.

A. A página volta a mostrar o andamento e o botão de interromper. (sugerida)
B. Nada muda; recarregar perde o controle do processamento.
X. Other (please specify)

[Answer]: A

## Q7. Depois de reiniciar a aplicação, o que deve continuar disponível dos resultados anteriores?

A. As planilhas já gravadas; a tela começa vazia, como hoje. (sugerida)
B. As planilhas e também a última tabela de volta na tela. (exige guardar a tabela em disco)
X. Other (please specify)

[Answer]: A

## Q8. Um processamento interrompido deve aparecer no painel de estatísticas?

Os dados lidos e a planilha parcial são descartados em qualquer opção.

A. Sim, só como registro marcado "interrompido", sem os dados das notas. (sugerida: mantém o histórico do que foi executado)
B. Não; nada fica registrado.
X. Other (please specify)

[Answer]: B

## Q9. Retirar a senha de PDF dos três scripts de depuração entra nesta entrega?

Você já pediu para retirá-la do `application.properties`. O mesmo valor está escrito em `debug_simple.py`, `debug_validation.py` e `test_pdf_extract.py`, em `src/validations/`. O histórico do git não muda em nenhuma opção.

A. Sim; os scripts passam a usar a senha da configuração. (sugerida: segue a nova regra de não versionar segredos)
B. Não; fica como pendência para outra entrega.
X. Other (please specify)

[Answer]: X. Devemos remover da versão quando for commitada na Branch o no PR a ser enviado para o repositório remoto

## Q10. Na imagem de dividendos, parar no meio ou esperar a leitura acabar?

Sua resposta à Q1 é "termina o arquivo atual e para". Na Q2, "a leitura para de verdade, no mesmo prazo da Q1". Como a aba de dividendos lê uma imagem por vez, terminar o arquivo atual seria terminar a leitura inteira, e nada pararia no meio.

A. Parar a leitura no meio. As notas continuam terminando o arquivo atual. (sugerida: cumpre a Q2; é mais trabalhoso)
B. Deixar a imagem atual terminar e descartar o resultado. A tela fica em "Interrompendo" até acabar. (segue a Q1; é mais simples)
X. Other (please specify)

[Answer]: B

## Q11. Sem a senha no repositório, de onde a aplicação deve lê-la no seu computador?

Com `pdf.password` vazio em `application.properties`, os PDFs protegidos deixam de abrir aqui até a senha ser informada em algum lugar.

A. De um arquivo local que o git ignora, como `resouces/application.local.properties`, que complementa o arquivo atual. (sugerida: não há risco de commitar por engano)
B. De uma variável de ambiente.
C. Você escreve a senha no `application.properties` do seu computador e cuida para não commitar. (nada muda no código; há risco de commit acidental)
X. Other (please specify)

[Answer]: C
## Consolidated Summary Confirmation

Respostas:

- **Como para:** termina o arquivo que está sendo lido e para; não há prazo máximo nem aviso de demora. No modo paralelo, terminam os arquivos já em leitura (até 4).
- **Dividendos:** a imagem atual termina de ser lida e o resultado é descartado; a tela fica em "Interrompendo" até lá. Isso substitui a resposta da Q2.
- **Reiniciar (Rust):** passa a reiniciar de verdade.
- **Dividendos no Mac e no Linux (Rust):** a leitura de imagens passa a funcionar nos dois.
- **Um de cada vez:** notas e dividendos não rodam ao mesmo tempo.
- **Recarregar a página:** o andamento e o botão de interromper voltam.
- **Depois de reiniciar:** ficam as planilhas já gravadas; a tela começa vazia.
- **Estatísticas:** um processamento interrompido não é registrado.
- **Senha:** os três scripts passam a usar a senha da configuração; nada com a senha é commitado. No seu computador, você a escreve no `application.properties` e cuida para não commitar.

Suposições que entram nos requisitos se você não disser o contrário:

- Reiniciar e Encerrar também esperam o arquivo atual terminar.
- Interromper não gera planilha; os parciais são apagados e as planilhas anteriores ficam intactas.
- Se a planilha final já estiver sendo gravada, o processamento termina normalmente.
- O defeito da porta no Reiniciar da versão Python é corrigido junto.
- Ficam fora: pausar e retomar, limpar o histórico do git, autenticação no servidor e o nome de arquivo sem limpeza no upload da versão Rust.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
