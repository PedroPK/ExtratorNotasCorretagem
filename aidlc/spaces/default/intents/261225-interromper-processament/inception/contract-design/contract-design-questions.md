# Perguntas: contratos entre as partes

Contexto: a página conversa com o servidor local por rotas HTTP. Hoje já existem as rotas de iniciar (`/api/process/start`), consultar (`/api/process/status/{job_id}`) e cancelar (`/api/process/cancel/{job_id}`), iguais nas versões Python e Rust. Preencha a letra depois de cada `[Answer]:`.

## Q1. A versão Rust deve seguir o mesmo contrato HTTP da versão Python?

A. Sim. Um contrato só, definido na parte Python; a versão Rust repete rotas, campos, estados e mensagens (sugerida)

B. Não. Cada versão define o próprio contrato

X. Other (please specify)

[Answer]: A

## Q2. O que fazer com as rotas e nomes atuais?

A. Manter a rota `/api/process/cancel/{job_id}` e os estados `cancelling` e `cancelled` por dentro; a tela mostra "Interrompendo" e "Interrompido". Só há acréscimos (sugerida)

B. Trocar rota e estados para nomes com "interrupt", sem manter os antigos

X. Other (please specify)

[Answer]: A

## Q3. Como uma janela parada descobre um processamento iniciado em outra?

A. Uma rota nova devolve o processamento atual. A página consulta ao abrir e antes de Processar, Reiniciar e Encerrar; o servidor recusa um segundo início (sugerida)

B. A página consulta essa rota o tempo todo, a cada poucos segundos

X. Other (please specify)

[Answer]: A

## Q4. O que fazer com `POST /api/process`, que processa e só responde no fim? A página não usa essa rota.

A. Passa a obedecer "um processamento por vez": é recusada se houver outro, e o botão Interromper também a para (sugerida)

B. Fica como está, fora do controle

C. É removida

X. Other (please specify)

[Answer]: A

## Q5. Como Reiniciar e Encerrar respondem quando há processamento em andamento?

A. Respondem na hora que estão interrompendo; o servidor age só depois que o processamento parar (sugerida)

B. Só respondem depois que o processamento parar

X. Other (please specify)

[Answer]: A

## Consolidated Summary Confirmation

- Um contrato HTTP só, definido em Python e repetido em Rust.
- A rota de cancelar e os estados atuais são mantidos; a tela mostra "Interrompendo" e "Interrompido"; só há acréscimos.
- Uma rota nova informa o processamento atual; a página consulta ao abrir e antes de Processar, Reiniciar e Encerrar; um segundo início é recusado.
- `POST /api/process` obedece "um processamento por vez" e também pode ser interrompida.
- Reiniciar e Encerrar respondem na hora que estão interrompendo e só agem depois que o processamento parar.

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
