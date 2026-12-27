# Dependências externas

Um **Bolt** é uma rodada de construção de um pedaço do trabalho.

| Dependência | Quem cuida | Prazo | Bloqueia | Se atrasar ou faltar |
|---|---|---|---|---|
| Biblioteca e modelos RapidOCR | Projeto externo, baixado pelo agente desenvolvedor | Sem prazo | Bolt 4 (U4) | Parar e decidir com a pessoa responsável |
| Executores do GitHub (Windows, Mac, Linux) | GitHub e pessoa responsável (enviar o branch) | Sem prazo | Pull request | Entrega espera |
| Máquina Windows ou Linux para teste à mão | Pessoa responsável | Antes do pull request | Pull request | Registrar como não verificado só com a sua decisão |

| Pacotes Python para os testes | Índice público de pacotes, instalados pelo agente desenvolvedor | Início do Bolt 1 | Bolt 1 (U1) | Parar e avisar a pessoa responsável |

Não há APIs, dados ou aprovações de outras equipes.
