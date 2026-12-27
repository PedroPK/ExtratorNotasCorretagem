# Requisitos: interromper o processamento

## Fontes

- [Intenção aprovada](../../ideation/intent-capture/intent-statement.md) (`intent-statement`)
- [Escopo](../../ideation/scope-definition/scope-document.md) (`scope-document`)
- [Registro de decisões](../../ideation/approval-handoff/decision-log.md) e [rascunhos de tela](../../ideation/rough-mockups/wireframes.md)
- [Respostas desta etapa](requirements-analysis-questions.md), citadas como Q1 a Q11
- Levantamento do código: `business-overview`, `architecture` e `code-structure`, em `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/`
- [Práticas do projeto](../practices-discovery/team-practices.md) (`team-practices`)

## Análise da intenção

Quem processa notas de corretagem ou extratos de dividendos precisa parar um processamento em andamento e começar outro sem esperar o fim do atual. Reiniciar e Encerrar também devem parar o que estiver rodando. Vale para as versões Python e Rust, com testes que provem a parada, documentação, screenshots e changelog.

Tipo: nova funcionalidade sobre código existente. Abrange as duas versões (servidor e página). Complexidade: moderada a alta.

Situação atual, obtida por leitura do código: nenhuma tela usa a rota de cancelamento; em Python ela só atua entre arquivos no modo sequencial e ainda grava a planilha parcial; em Rust não tem efeito.

## Requisitos funcionais

Salvo indicação contrária, todos valem para Python e para Rust.

### FR1. Botão de interromper

- **FR1.1** Nas abas Notas de corretagem e Extrato de dividendos há o botão **Interromper processamento**, ao lado do de processar, visível somente enquanto há processamento em andamento. Origem: D-07.
- **FR1.2** O clique pede confirmação. O processamento continua enquanto a pergunta está aberta; se terminar nesse intervalo, a pergunta se fecha e o resultado completo é mostrado. Origem: D-08.
- **FR1.3** Após a confirmação, a tela mostra "Interrompendo", não aceita um segundo clique e só mostra "Interrompido" depois que a atividade parou de fato.
- **FR1.4** Se o pedido de interrupção falhar, a tela informa que o processamento continua e permite tentar de novo.

### FR2. Como o processamento para

- **FR2.1** Em notas, o arquivo em leitura termina e nenhum outro é iniciado. No modo paralelo, terminam só os arquivos já em leitura (no máximo o número de workers). Não há prazo máximo nem aviso de demora. Origem: Q1.
- **FR2.2** Em dividendos, a imagem em leitura termina, o resultado é descartado e a tela fica em "Interrompendo" até o fim. Origem: Q10, que substitui a Q2.
- **FR2.3** Um processamento interrompido não gera planilha, não mostra resultados e não entra no painel de estatísticas. Os arquivos parciais e temporários que ele criou são apagados. Origem: D-02, Q8.
- **FR2.4** As planilhas e resultados anteriores permanecem sem alteração. Origem: D-02.
- **FR2.5** Se a planilha final já estiver sendo gravada, o pedido não interrompe: o processamento termina normalmente.

### FR3. Depois da interrupção

- **FR3.1** A tabela que estava na tela quando o processamento interrompido começou volta, com totais e link de download, identificada como resultado anterior. Sem resultado anterior, a tela diz que não há. Origem: D-10.
- **FR3.2** Filtros e arquivos selecionados continuam preenchidos.
- **FR3.3** É possível iniciar e concluir um novo processamento em seguida.

### FR4. Reiniciar e Encerrar

- **FR4.1** Com um processamento em andamento, Reiniciar e Encerrar avisam e pedem confirmação. Sem processamento, funcionam como hoje. Origem: D-09.
- **FR4.2** Confirmado, o processamento é interrompido conforme FR2, e só depois a aplicação reinicia ou encerra.
- **FR4.3** Reiniciar da versão Rust passa a reiniciar de fato a aplicação. Origem: Q3.
- **FR4.4** Corrigir o defeito do Reiniciar em Python, em que o processo auxiliar vigia a porta 8000 enquanto o servidor usa a 8010 quando não há `--port`.
- **FR4.5** Depois de reiniciar, a tela começa vazia; as planilhas já gravadas continuam disponíveis. Origem: Q7.

### FR5. Um processamento por vez

- **FR5.1** A aplicação aceita um único processamento de cada vez, entre notas e dividendos. O servidor recusa um segundo início, e a outra aba avisa que há um em andamento. Origem: Q5.
- **FR5.2** Ao recarregar a página, ou abri-la em outra janela, durante um processamento, ela mostra o andamento e o botão de interromper. Origem: Q6.

### FR6. Leitura de dividendos no Mac e no Linux (Rust)

- **FR6.1** A versão Rust passa a ler imagens de dividendos no Mac e no Linux, sem serviço externo. Hoje ela só funciona no Windows e, nos outros, termina com zero registros. Origem: Q4, D-05.
- **FR6.2** Se a leitura não puder ser feita, a tela informa o motivo, em vez de concluir com zero registros.

### FR7. Senha de PDF fora do repositório

- **FR7.1** `debug_simple.py`, `debug_validation.py` e `test_pdf_extract.py`, em `src/validations/`, passam a usar a senha da configuração. Origem: Q9.
- **FR7.2** Nenhum commit ou pull request desta entrega contém a senha. No computador de quem usa, ela é escrita em `application.properties` e não é commitada. Origem: Q9, Q11.

### FR8. Documentação e versão

- **FR8.1** `CHANGELOG.md`, `README.md` e `docs/QUICKSTART.md` explicam o botão novo e o novo comportamento de Reiniciar e Encerrar.
- **FR8.2** Há screenshots novos em `docs/img/` mostrando o botão. O modo demo precisa permitir a interrupção para que possam ser gerados.
- **FR8.3** A versão pronta recebe registro no changelog e uma tag do git. Origem: práticas do projeto.

## Requisitos não funcionais

- **NFR1 (Verificabilidade):** há testes, separados para Python e Rust, que provam que após o pedido nenhum arquivo novo é iniciado, nenhuma planilha é gravada e um novo processamento é concluído; e que Reiniciar e Encerrar, com processamento ativo, param antes de agir. Os testes de concorrência controlam a leitura sem PDFs reais.
- **NFR2 (Cobertura):** pelo menos 80% das linhas do código novo ou alterado; o total é só informado.
- **NFR3 (Plataformas):** funciona e é verificado em Windows, Mac e Linux. Origem: D-04, D-13.
- **NFR4 (Automação):** os testes rodam no GitHub a cada pull request, nos três sistemas, e precisam passar antes do merge. Os testes de ponta a ponta não podem ser ignorados ali.
- **NFR5 (Qualidade):** o código alterado passa em Black, Ruff, `cargo fmt` e `cargo clippy`.
- **NFR6 (Acessibilidade):** o botão e as confirmações funcionam pelo teclado; as mudanças de estado são anunciadas e não dependem só de cor.
- **NFR7 (Confiabilidade):** falhas de interrupção, reinício ou encerramento são mostradas na tela e registradas, sem falso sucesso.

## Restrições

- A página existe em duas cópias (`src/webapp.py` e `rust/assets/notes.html`), que mudam juntas.
- A implementação segue Python primeiro, Rust depois, na mesma entrega, começando pela interrupção de notas em Python de ponta a ponta. Origem: D-06, práticas do projeto.
- As partes se juntam em `feature/interromper-execucao`, e um único pull request leva tudo ao `main`.
- Antes do trabalho em Rust, o `main` (que leva a biblioteca `zip` à versão 9) é trazido ao branch, e a compilação é conferida.
- `scripts/run_tests.sh` e `scripts/run_sast.sh` podem indicar sucesso com falhas; não servem de prova sem correção.
- Sem push forçado e sem segredos em commits.

## Premissas

- Reiniciar e Encerrar esperam o arquivo em leitura terminar, como o botão de interromper (decorre de Q1).
- Os parciais podem ser apagados com segurança, pois não são usados para retomar.
- O encerramento pelo terminal (Ctrl+C) continua como está.

## Fora do escopo

- Pausar e retomar de onde parou, ou guardar resultados parciais.
- Parar a leitura no meio de um arquivo ou de uma imagem.
- Apagar a senha do histórico do git.
- Autenticação no servidor e limpeza do nome do arquivo enviado na versão Rust (achados fora do pedido).
- Integrações externas novas.

## Perguntas em aberto

- Qual biblioteca faz a leitura de imagens em Rust no Mac e no Linux (FR6.1): a definir no desenho.
- Qual ferramenta mede a cobertura em Rust (NFR2).
- Textos, termos ("cancelado" ou "interrompido") e estado de cada botão: telas detalhadas.
