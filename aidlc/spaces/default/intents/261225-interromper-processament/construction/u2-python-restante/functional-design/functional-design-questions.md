# Desenho funcional da U2: perguntas

Os requisitos, as telas e o contrato já definem quase tudo. Resta um caso em que duas decisões anteriores se cruzam.

Escreva a letra depois de `[Answer]:`.

## Question 1

Você confirmou **Reiniciar** ou **Encerrar** com um processamento em andamento. A leitura parou, mas a aplicação **não conseguiu apagar algum arquivo parcial**. O que ela deve fazer?

Já decidido: a falha ao apagar deixa o processamento como "Interrompido", com um aviso e o caminho da pasta. E se a interrupção falhar, a aplicação não reinicia nem encerra.

A. Reiniciar ou encerrar mesmo assim. O processamento parou; o caminho da pasta que sobrou fica registrado no log.

B. Não reiniciar nem encerrar. A tela mostra o aviso com o caminho, e você clica de novo se quiser prosseguir.

X. Other (please specify)

[Answer]: A
