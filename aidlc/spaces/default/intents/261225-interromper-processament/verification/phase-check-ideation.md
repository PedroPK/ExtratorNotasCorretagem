# Verificação da fase: da ideação ao detalhamento

## Resultado

**Consistente, com avisos.** Não há contradição entre intenção, escopo e lista priorizada. Os avisos abaixo seguem para os requisitos.

## Da intenção à lista priorizada

| Pedido na intenção | Escopo | Lista priorizada | Situação |
|---|---|---|---|
| Botão para interromper | S1 | 1 e 3 | Coberto |
| Começar outro processamento em seguida | S2 | 1 e 3 | Coberto |
| Reiniciar interrompe | S3 | 2 e 4 | Coberto |
| Encerrar interrompe | S4 | 2 e 4 | Coberto |
| Descartar parciais e manter anteriores | S5 | 1 a 4 | Coberto |
| Testes que comprovem a interrupção | S6 | 1 a 4 | Coberto |
| Documentação, screenshots e changelog | S7 | 5 | Coberto |

S8 (Windows, Mac e Linux) vem do registro de restrições e vale para os itens 1 a 4.

## Cobertura

| Verificação | Resultado |
|---|---|
| Pedidos da intenção presentes no escopo | 7 de 7 (100%) |
| Capacidades do escopo presentes na lista priorizada | 8 de 8 (100%) |
| Capacidades tratadas na viabilidade ou no registro de restrições | 8 de 8 (100%), com ressalva em S1 |

## Avisos

- **S1, aba de dividendos:** a viabilidade não avaliou se a leitura de uma imagem pode ser parada no meio.
- **S3, versão Rust:** o reinício atual não reinicia a aplicação de fato; falta decidir se esta entrega o completa.
- **S1 a S5:** a viabilidade é condicionada. A parada efetiva ainda não foi comprovada em nenhuma das versões.
- **S8:** há acesso declarado aos três sistemas, mas nenhum teste foi feito ainda.
- **Tempo máximo de interrupção:** não definido.

## Aprovação

- [x] Aprovado pela pessoa responsável pelo produto
