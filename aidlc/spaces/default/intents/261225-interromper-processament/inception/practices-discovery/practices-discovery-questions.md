# Perguntas sobre as práticas do projeto

## Contexto

O [rascunho das práticas](team-practices.md) registra o que o histórico e os arquivos do projeto já mostram, como o uso de branches curtos e pull requests para o `main`. Estas perguntas tratam só do que eles não respondem. As respostas passam a valer para este projeto, não apenas para esta entrega, exceto a Q1 e a Q5, que falam só dela.

A opção marcada como sugerida é uma recomendação; escolha a que preferir.

## Q1. Construir primeiro uma fatia fina, de ponta a ponta?

Um "walking skeleton" é uma versão mínima que funciona do início ao fim, feita primeiro para provar que as peças se conectam antes do restante.

A. Sim: primeiro, interromper uma leitura de notas na versão Python, do botão até a prova de que parou. (sugerida: ainda não há prova de que o processamento para de fato, e esse é o maior risco)
B. Não; construir as partes na ordem do plano.
X. Other (please specify)

[Answer]: A

## Q2. Quando os testes devem ser escritos?

A. Depois de cada parte do código. (sugerida: é o que menos muda a rotina)
B. Antes do código: o teste falha primeiro, e o código o faz passar.
C. Misto: antes para a interrupção, depois para o restante. (dá uma prova mais forte da interrupção)
X. Other (please specify)

[Answer]: A

## Q3. Quanto do código os testes devem exercitar?

Cobertura é a porcentagem de linhas de código executadas pelos testes. A atual nunca foi medida, e a versão Rust ainda não tem ferramenta para isso.

A. Pelo menos 80% do código novo ou alterado; o total é só informado. (sugerida: não obriga a testar código antigo sem relação com a entrega)
B. Pelo menos 80% do projeto inteiro.
C. Sem porcentagem mínima; basta testar cada comportamento pedido.
X. Other (please specify)

[Answer]: A

## Q4. Os testes devem rodar sozinhos no GitHub a cada pull request?

Hoje só rodam quando alguém os executa no computador. Em qualquer opção, você continua podendo testar nas suas máquinas. Reiniciar e encerrar de verdade ainda podem exigir conferência manual.

A. Sim, em Windows, Mac e Linux, e precisam passar antes do merge. (sugerida: a entrega precisa funcionar nos três)
B. Sim, só em Linux; Windows e Mac são testados à mão.
C. Não; continuam manuais nos três sistemas.
X. Other (please specify)

[Answer]: A

## Q5. Como as partes desta entrega chegam ao `main`?

A. Juntam-se no branch da funcionalidade, e um único pull request leva tudo. (sugerida: Python e Rust são uma só entrega)
B. Cada parte tem seu próprio pull request.
C. Cada parte entra direto no `main`, em um commit único.
X. Other (please specify)

[Answer]: A

## Q6. Como marcar uma versão pronta?

A. Changelog e uma etiqueta (tag) no git. (sugerida: custa pouco e facilita voltar à versão anterior)
B. Só o changelog, como hoje.
C. Changelog, tag e programas prontos para baixar. (aumenta o trabalho desta entrega)
X. Other (please specify)

[Answer]: A

## Q7. Quais verificações de estilo devem bloquear uma entrega?

A. As automáticas de Python e Rust, só no código alterado. (sugerida: não mistura uma limpeza geral com esta entrega)
B. As mesmas, no projeto inteiro.
C. Nenhuma; só avisam.
X. Other (please specify)

[Answer]: A

## Q8. Quais regras já escritas no projeto devem valer sempre?

Você pode escolher várias, por exemplo `A, B, C`. (sugeridas: A, B e C)

A. Nunca levar os arquivos de instalação do AI-DLC ao `main`.
B. Nunca fazer push forçado nem incluir segredos em commits. Hoje há uma senha de PDF versionada em `resouces/application.properties`; escolher esta opção a registra como pendência.
C. Sempre atualizar changelog, documentação e, se a tela mudar, os screenshots.
D. Nenhuma; continuam só como orientação.
X. Other (please specify)

[Answer]: B, C. Remover essa senha de PDF do applications.properties

## Consolidated Summary Confirmation

- **Começo:** primeiro, interromper uma leitura de notas na versão Python, do botão até a prova de que parou; depois, o restante.
- **Testes:** escritos depois de cada parte do código, cobrindo pelo menos 80% do código novo ou alterado. A cobertura total é só informada.
- **GitHub:** os testes rodam a cada pull request em Windows, Mac e Linux e precisam passar antes do merge.
- **Entrega:** as partes se juntam no branch da funcionalidade, e um único pull request leva tudo ao `main`.
- **Versão pronta:** changelog e uma tag no git.
- **Estilo:** as verificações automáticas de Python e Rust bloqueiam a entrega, só no código alterado.
- **Regras que valem sempre:** nunca fazer push forçado nem incluir segredos em commits; sempre atualizar changelog, documentação e, se a tela mudar, os screenshots.
- **Arquivos do AI-DLC fora do `main`:** continua como orientação do projeto, não como regra fixa, porque a opção A da Q8 não foi escolhida.
- **Senha de PDF:** já removida de `resouces/application.properties`. Ficam como pendências o mesmo valor em três scripts de `src/validations/` e no histórico do git.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
