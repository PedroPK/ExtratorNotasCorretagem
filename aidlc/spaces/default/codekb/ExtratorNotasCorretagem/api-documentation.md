# Documentação de APIs

## Interface de notas (`src/webapp.py`)

FastAPI serve a página e as rotas abaixo. As operações de extração são locais e baseadas em arquivos; o payload detalhado varia conforme o endpoint. Não foi observada autenticação geral, rate limiting ou middleware de autorização para processamento/upload. Shutdown/reboot dependem de a aplicação ter sido iniciada com a permissão local correspondente; não equivalem a autenticação de usuário.

| Método e rota | Entrada principal | Resposta/efeito |
|---|---|---|
| `GET /` | — | HTML da aplicação com abas, formulários, preview e ações. |
| `POST /api/process-image` | Upload de imagem e data opcional de fallback | Extrai registros de dividendos por OCR; retorna status, colunas, registros/preview e `sheets_text` tabulado. Rejeita tipo não-imagem com erro 400. |
| `POST /api/process` | Um ou mais arquivos; filtros/ordem/formato/orquestração | Processa síncrono; retorna quantidade, preview, URL de download e TSV em `sheets_text`. |
| `POST /api/process/start` | Upload de arquivos e opções do job | Inicia processamento assíncrono e retorna `job_id`. |
| `GET /api/process/input` | — | Informa diretório configurado e número de PDFs disponíveis. |
| `POST /api/process/input/start` | Opções do job para pasta configurada | Inicia job assíncrono usando PDFs da pasta; diretório vazio é rejeitado. |
| `GET /api/process/status/{job_id}` | ID no path | Retorna estado, progresso, arquivo/worker corrente e resultado final quando disponível. |
| `POST /api/process/cancel/{job_id}` | ID no path | Sinaliza cancelamento; estados terminais permanecem inalterados. |
| `GET /api/system/health` | — | Estado e identificador do processo; inclui disponibilidade da orquestração. |
| `POST /api/system/shutdown` | — | Desliga o servidor somente quando a capacidade foi habilitada no entrypoint; caso contrário retorna 403. |
| `POST /api/system/reboot` | — | Agenda reinício somente quando habilitado e sem job em processamento; responde conflito se houver job ativo. |
| `GET /api/download/{filename}` | Nome do arquivo no path | Serve arquivo exportado, se encontrado na pasta de saída. |

### Fluxo de tabela e cópia

- O resultado de notas conserva os registros completos; a tabela do navegador mostra no máximo 400 linhas e comunica truncamento.
- O payload de backend contém `sheets_text` separado por tabulações para o conjunto completo, não somente o preview.
- O frontend usa `navigator.clipboard.writeText`; em falha, mostra uma alternativa de texto conforme o código examinado.
- A cópia não faz chamada à API do Google. O conteúdo é colocado na área de transferência para colagem manual.
- A resposta de `/api/process-image` segue outro schema: `Data`, `Ticker`, `Tipo`, `Quantidade`, `Valor Recebido`.

## Dashboard (`src/stats_webapp.py`)

| Método e rota | Entrada | Resposta |
|---|---|---|
| `GET /` | — | HTML do dashboard de histórico, tema e estatísticas. |
| `GET /api/history` | Query opcional `limit` | JSON de resumo e execuções recentes, incluindo modo, workers, duração e totais disponíveis. |

O dashboard lê arquivos de estatística no filesystem local (`resouces/output/stats` pela documentação/código). O servidor do dashboard é descrito para loopback local.

## CLI

`src/extratorNotasCorretagem.py` fornece entrada via argumentos para filtro de ano (`--year`/`-y`), ticker (`--ticker`/`-t`), ordenação (`--sort-by`/`-s`) e escolha da orquestração (`--orchestration`/`--no-orchestration`), além do processamento configurado. Valores aceitos e default da orquestração são controlados pelo parser, configuração e feature flag.

## API externa e formatos

O módulo de geração de mapeamento contém chamadas auxiliares a serviços HTTP/fontes externas para procurar tickers. Não há contrato de API externa versionado ou especificação OpenAPI encontrada. Os contratos primários são as rotas FastAPI e os arquivos exportados; a API pública do projeto não é apresentada como serviço remoto autenticado.

## Observações operacionais e de segurança

- O entrypoint da web usa host amplo como padrão; em conjunto com ausência de autenticação geral, a exposição além do loopback merece avaliação no ambiente de uso.
- Rotas de shutdown/reboot têm gate de inicialização e checagem de jobs, não um sistema de identidade/roles.
- Não foram encontrados controles declarados de rate limiting. Limites de tamanho de upload não foram estabelecidos nesta síntese.
- Não foi encontrada documentação OpenAPI mantida no repositório como contrato de produto.
