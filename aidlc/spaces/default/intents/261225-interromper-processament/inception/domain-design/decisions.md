# Decisões de arquitetura

Fontes: [componentes](components.md), [requisitos](../requirements-analysis/requirements.md) (`requirements`), [histórias](../user-stories/stories.md) (`stories`), `architecture`, `component-inventory` e [práticas](../practices-discovery/team-practices.md) (`team-practices`).

## ADR-001: Um gerenciador de processamentos único

- **Context**: só pode haver um processamento por vez, e a página recarregada precisa recuperá-lo.
- **Decision**: um gerenciador por versão, dono do estado, usado por notas e dividendos.
- **Consequences**: regras num só lugar; a leitura de imagem deixa de ser uma requisição única e passa a ter identificador e resultado guardado no servidor.
- **Alternatives Rejected**: um controle por aba (regra duplicada e marca compartilhada na página, defeito atual).

## ADR-002: Parada cooperativa entre arquivos

- **Context**: a pessoa escolheu terminar o arquivo em leitura (sem prazo máximo).
- **Decision**: um sinal consultado antes de cada arquivo, nos modos sequencial e paralelo, sem matar threads.
- **Consequences**: simples e seguro para os arquivos; um arquivo ou imagem grande atrasa a parada.
- **Alternatives Rejected**: processo filho encerrado à força (para na hora, mas complica a coleta de resultados e não é pedido).

## ADR-003: Estado em memória

- **Context**: o resultado precisa sobreviver a recarregar a página, não a reiniciar a aplicação.
- **Decision**: guardar o processamento atual em memória no servidor.
- **Consequences**: nada novo em disco; depois de reiniciar, restam as planilhas.
- **Alternatives Rejected**: persistir em disco (trabalho sem requisito).

## ADR-004: RapidOCR dentro do Rust no Mac e no Linux

- **Context**: a leitura em Rust só funciona no Windows; não pode haver serviço externo.
- **Decision**: rodar os mesmos modelos do RapidOCR da versão Python, dentro do Rust.
- **Consequences**: resultados próximos aos do Python; programa maior e nova dependência nativa. A viabilidade da biblioteca Rust ainda não foi verificada e é o maior risco técnico.
- **Alternatives Rejected**: Tesseract instalado (instalação à parte e resultados diferentes); chamar o Python (a versão Rust passaria a depender dele).
- **Security**: baixar modelos apenas de origem conhecida e conferir o hash.

## ADR-005: Reinício da versão Rust

- **Context**: o botão hoje não reinicia; o Windows não permite substituir o próprio processo.
- **Decision**: substituir o processo no Mac e no Linux; no Windows abrir um novo e encerrar o atual.
- **Consequences**: dois caminhos, ambos testados nos três sistemas; no Windows é preciso tratar a porta ainda ocupada.
- **Alternatives Rejected**: processo auxiliar em todos os sistemas (mais partes móveis); só encerrar no Windows (contraria FR4.3).
- **Security**: as rotas de sistema mantêm as restrições de origem atuais.
