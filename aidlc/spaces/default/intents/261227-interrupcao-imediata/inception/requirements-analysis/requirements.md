# Requisitos: interrupção imediata

## Fontes

- Pedido: "testando manualmente, vejo que esperar concluir o processamento dos arquivos já iniciados é lento e um desperdício de tempo. Quero alterar a especificação para que a interrupção se dê sem esperar isso."
- [Respostas desta etapa](requirements-analysis-questions.md), citadas como Q1 a Q3
- [Requisitos anteriores](../../../261225-interromper-processament/inception/requirements-analysis/requirements.md), que este documento altera
- Levantamento do código: `business-overview`, `architecture` e `code-structure`, em `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/`

## Análise da intenção

Quem interrompe um processamento quer recomeçar na hora, sem gastar tempo nem processador com uma leitura que será descartada. Tipo: melhoria de funcionalidade existente, nas versões Python e Rust. Complexidade: alta, porque a leitura passa a rodar em um processo que pode ser encerrado.

Os requisitos anteriores continuam valendo, menos FR1.3 (só o tempo de "Interrompendo"), FR2.1, FR2.2 e o item de fora do escopo "Parar a leitura no meio de um arquivo ou de uma imagem".

## Requisitos funcionais

Todos valem para Python e para Rust.

### FR1. Parada imediata

- **FR1.1** Em notas, o pedido encerra na hora a leitura dos arquivos em andamento, no modo sequencial e no paralelo; nenhum outro é iniciado. Substitui o FR2.1 anterior. Origem: pedido, Q1.
- **FR1.2** Em dividendos, o pedido encerra na hora a leitura da imagem. Substitui o FR2.2 anterior. Origem: pedido, Q1.
- **FR1.3** A leitura é de fato encerrada: depois de a tela mostrar "Interrompido", nenhum processo da leitura continua usando o computador. Origem: Q1.
- **FR1.4** Se não for possível encerrar a leitura, a tela informa a falha, sem mostrar "Interrompido". Origem: NFR7 anterior.
- **FR1.5** Reiniciar e Encerrar, com processamento ativo, usam a mesma parada imediata antes de agir. Origem: FR4.2 anterior, Q1.

### FR2. O que se mantém

- **FR2.1** Interrompido não gera planilha, resultado nem estatística, e os arquivos parciais e temporários são apagados, inclusive os do arquivo que estava sendo lido. Arquivos de entrada, planilhas anteriores e logs ficam como estão.
- **FR2.2** Se a planilha final já estiver sendo gravada, o pedido não interrompe e o processamento termina normalmente.
- **FR2.3** Continuam valendo a confirmação antes de interromper, a volta da tabela anterior, um processamento por vez e a retomada do andamento ao recarregar a página.
- **FR2.4** Um processamento que não é interrompido produz o mesmo resultado de hoje.

### FR3. Textos e documentação

- **FR3.1** Os textos que mandam esperar o arquivo ou a imagem em leitura terminar saem das duas páginas e do servidor.
- **FR3.2** `CHANGELOG.md` (nova versão), `README.md`, `docs/QUICKSTART.md` e os screenshots em `docs/img/` passam a descrever a parada imediata. Origem: regra do projeto.

## Requisitos não funcionais

- **NFR1 (Tempo de parada):** a tela mostra "Interrompido" em até 3 segundos depois da confirmação, mesmo no meio de um arquivo ou imagem. Origem: Q2.
- **NFR2 (Custo no uso normal):** um processamento não interrompido demora no máximo 2 segundos a mais que hoje, medido com os mesmos arquivos. Origem: Q3.
- **NFR3 (Verificabilidade):** testes em Python e em Rust provam que, com a leitura presa no meio de um arquivo, a interrupção encerra o processo, respeita o NFR1, não grava planilha e permite um novo processamento.
- **NFR4 (Plataformas):** funciona e é testado em Windows, Mac e Linux, nos testes automáticos do GitHub.
- **NFR5 (Qualidade):** ao menos 80% de cobertura das linhas novas ou alteradas; Black, Ruff, `cargo fmt` e `cargo clippy` sem problemas.

## Restrições

- A página existe em duas cópias (`src/webapp.py` e `rust/assets/notes.html`), que mudam juntas.
- O trabalho usa o branch `feature/interrupcao-imediata` e entra no `main` por pull request.
- Sem push forçado e sem segredos em commits; a senha de PDF não pode ir para a linha de comando do processo de leitura nem para os logs.

## Premissas

- A gravação da planilha continua sem interrupção, para não deixar arquivo pela metade.
- A execução pela linha de comando (Ctrl+C) continua como está.

## Fora do escopo

- Pausar e retomar, ou guardar resultados parciais.
- Mudar como o PDF ou a imagem são interpretados.

## Perguntas em aberto

- Como o processo de leitura é criado e reaproveitado em cada versão, para cumprir o NFR2 (a carga do leitor de imagem pode levar segundos): a definir na geração do código.
