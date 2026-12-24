# Requisitos: conversão para Rust

## Intent analysis

O objetivo é criar uma segunda versão da aplicação, escrita em Rust, que reproduza o comportamento da aplicação Python atual. A implementação Python permanece. Com as duas versões gerando as mesmas saídas úteis e métricas de execução identificadas por linguagem, será possível comparar o desempenho depois e decidir qual usar quando o critério for velocidade.

Fontes: pedido inicial [desc]; base de conhecimento da engenharia reversa; respostas [Q1] a [Q4].

## Functional requirements

### FR1. Manter a aplicação Python

A implementação Python em `src/` permanece executável e com o comportamento atual. [desc] [Q4]

- **FR1.1** Os comandos atuais da CLI, da web de notas e do dashboard continuam disponíveis a partir do código Python.
- **FR1.2** A versão Rust não substitui nem remove os módulos Python.

### FR2. Entregar a versão Rust no mesmo repositório

A versão Rust vive em uma pasta própria do mesmo repositório, com o Python intacto em `src/`. [Q4]

- **FR2.1** O código Rust fica em `rust/`.
- **FR2.2** A versão Rust lê a mesma configuração e os mesmos arquivos de mapeamento em `resouces/`, salvo caminho equivalente documentado.

### FR3. Reproduzir a extração de notas

A versão Rust processa pasta, ZIP ou PDFs de notas Clear/B3, inclusive PDF protegido pela senha configurada, e produz as operações `Data`, `Ticker`, `Operação`, `Quantidade` e `Preço`. [Q1] [codekb:business-overview]

- **FR3.1** Filtro de ano pelo nome do arquivo, filtro de ticker após a extração e ordenação por nome, data de modificação ou data de criação funcionam como na CLI Python.
- **FR3.2** Números brasileiros (`1.234,56`) são interpretados como na extração Python.
- **FR3.3** A resolução de ticker segue os mesmos estágios observados: regex B3, mapeamento em arquivo, dicionário interno e fuzzy.
- **FR3.4** Entre arquivos, a mesma data de pregão fica com o conjunto de mais operações; no empate, fica a primeira extração; as versões não são somadas. Continuação de página no mesmo arquivo é preservada.

### FR4. Exportar o mesmo conteúdo útil

Para o mesmo conjunto de PDFs e a mesma configuração, as operações exportadas são iguais às da versão Python, e os arquivos CSV, XLSX e JSON têm o mesmo conteúdo útil. Diferenças só de formatação irrelevante são aceitas. [Q2]

- **FR4.1** O XLSX mantém as abas Dados e Árvore e o preço com vírgula decimal, como a exportação Python.
- **FR4.2** A ordenação da saída por data ascendente é preservada.

### FR5. Processar em modo sequencial e paralelo local

A versão Rust oferece o laço sequencial e o processamento paralelo local equivalente ao `ThreadPoolExecutor` atual, com a mesma regra de reconciliação depois que os workers terminam. [Q1] [codekb:architecture]

- **FR5.1** A escolha entre sequencial e paralelo respeita a mesma precedência de flag: argumento da execução, variável de ambiente, configuração, senão desligado.

### FR6. Reproduzir a interface web de notas

A versão Rust oferece a interface web de notas de corretagem: upload, progresso, preview, cópia e download, com os mesmos fluxos de job (início, status, cancelamento). [Q1]

### FR7. Reproduzir o extrato de dividendos

A versão Rust lê a imagem de um extrato de dividendos e devolve as linhas e o texto tabulado equivalentes aos da aplicação Python. [Q1]

### FR8. Reproduzir o dashboard de estatísticas

A versão Rust oferece o dashboard de histórico de execuções, lendo os JSON de estatísticas. [Q1]

### FR9. Reproduzir os utilitários de mapeamento

A versão Rust oferece a coleta de descrições, a geração, a sanitização e a revisão do mapeamento descrição → ticker. [Q1]

### FR10. Continuar gerando métricas de execução

Cada execução, Python ou Rust, continua gravando as métricas de execução. Cada registro identifica se foi gerado pela aplicação Python ou pela versão Rust, para comparação posterior dos logs. [Q3] [desc]

- **FR10.1** Os campos já existentes (`elapsed_seconds`, médias, modo sequencial ou orquestrado, workers, descartes por sobreposição) continuam presentes.
- **FR10.2** O identificador da implementação (`python` ou `rust`) entra no JSON de execução.
- **FR10.3** A campanha de comparação lado a lado (mesma máquina, mesmo lote, memória) fica para depois; este trabalho só garante a geração comparável das métricas. [Q3]

### FR11. Garantir o mesmo comportamento com testes

Há testes que verificam que a versão Rust produz o mesmo comportamento da Python. A construção privilegia TDD e, quando couber, BDD, com testes e comportamento antes da implementação. [desc]

- **FR11.1** Para um conjunto fixo de PDFs de fixture, as operações e o conteúdo útil da exportação Rust coincidem com o resultado Python de referência.
- **FR11.2** As regras de deduplicação, filtro de ano, filtro de ticker e mapeamento têm testes próprios.
- **FR11.3** A suíte Python existente permanece verde.

## Non-functional requirements

### NFR1. Paridade verificável

Um teste automatizado falha se, para a fixture de referência, as operações ou o conteúdo útil da saída Rust divergirem da referência Python. [Q2]

### NFR2. Métricas comparáveis depois

Os JSON de execução das duas versões podem ser lidos pelo mesmo consumidor e distinguem a linguagem de origem. [Q3]

### NFR3. Testes primeiro

Cada requisito funcional desta lista tem pelo menos um teste que falha antes da implementação correspondente na versão Rust, no espírito de TDD. [desc]

### NFR4. Python intacto nos testes

A suíte Python existente continua passando depois da inclusão da versão Rust e do campo de identificação nas métricas. [Q4] [FR11.3]

## Constraints

- Linguagem da nova versão: Rust. [desc]
- A aplicação Python original é mantida. [desc] [Q4]
- Código Rust em pasta própria do mesmo repositório. [Q4]
- Comportamento de referência: a aplicação Python atual, documentada na engenharia reversa. [desc]
- Escopo funcional: tudo o que a aplicação Python faz hoje. [Q1]

## Assumptions

- A pasta da versão Rust será `rust/`, o exemplo aceito em [Q4].
- “Formatação irrelevante” em [Q2] cobre diferenças de espaçamento, ordem de chaves JSON e detalhes de serialização que não alteram os valores das operações nem as abas úteis.
- A comparação de desempenho com memória e o mesmo lote será feita depois, pelos logs, e não faz parte desta entrega. [Q3]
- Acrescentar o identificador de linguagem nas métricas Python é uma mudança aditiva, sem alterar a extração.

## Out of scope

- Substituir ou aposentar a aplicação Python.
- Redis, containers e Kubernetes do plano de orquestração; o paralelo atual é local.
- Itens ainda abertos em `docs/ToDos.txt` que a aplicação Python também não faz: preço médio, gráficos de alocação, estatísticas de volume (itens 4, 5 e 15).
- Executar agora a campanha de benchmark Python versus Rust. [Q3]
- CI novo, SAST e demais itens de infraestrutura não pedidos.

## Open questions

- Nenhuma bloqueante. A escolha da pilha HTTP/OCR em Rust fica para a geração de código, desde que o comportamento observável seja o da aplicação Python.

## Sources

- Initial description: Faça uma conversão da nossa aplicação, que atualmente foi escrita em Python, para outra utilizando a linguagem Rust. Você deve manter a implementação original, mas com base na documentação existente, em eventuais complementações que você entenda ser necessária a partir de engenharia reversa, implementar as funcionalidades em Rust, criando uma outra versão de nossa aplicação. O objetivo é comparar a performance da aplicação executando em Rust com a atualmente existente em Python, e assim decidirmos qual delas deve ser a escolhida quando o objetivo for o desempenho. Para isso, a coleta de métricas é algo importante, obviamente garantindo que a aplicação funciona tal qual a existente em Python. Implemente os testes para garantirmos que nossa nova aplicação em Rust mantenha o mesmo comportamento. Privilegie o uso de TDD, talvez BDD também, fazendo os testes e comportamento como prioridade para que nossa nova aplicação surja com os mesmos resultados e funcionalidades. [desc]
- Workflow-selected scope: express [scope]
- [Q1] escopo completo da aplicação Python
- [Q2] operações iguais e mesmo conteúdo útil dos arquivos de saída
- [Q3] métricas contínuas com identificação Python ou Rust; comparação depois
- [Q4] pasta própria no mesmo repositório
- `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/business-overview.md`
- `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/architecture.md`
- `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/code-structure.md`

## Assumptions & Open Questions

- Assumption: a pasta Rust é `rust/`.
- Assumption: formatação irrelevante não altera valores nem abas úteis.
- Assumption: o benchmark lado a lado fica para depois.
- Open questions: None.
