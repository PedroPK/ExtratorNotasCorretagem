# Personas

Fontes: [requisitos](../requirements-analysis/requirements.md), `business-overview` e `component-inventory`, em `aidlc/spaces/default/codekb/ExtratorNotasCorretagem/`, e [práticas do projeto](../practices-discovery/team-practices.md) (`team-practices`).

## P1. Quem processa as próprias notas

| Aspecto | Descrição |
|---|---|
| Papel | Pessoa que processa notas de corretagem e extratos de dividendos no próprio computador, e também mantém o projeto. |
| Contexto | Usa a versão Python ou a Rust pela página no navegador, em Windows, Mac ou Linux. |
| Objetivos | Extrair os lançamentos para planilha; corrigir um engano sem esperar o fim de um lote. |
| Dores | Não consegue parar um processamento; Reiniciar e Encerrar são bloqueados; recarregar a página perde o controle. |

## Relações e prioridade

Há uma única persona, com prioridade máxima.
