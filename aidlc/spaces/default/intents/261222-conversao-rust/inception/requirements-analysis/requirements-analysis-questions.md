# Requirements Analysis Questions

A aplicação Python atual tem CLI de extração, interface web de notas e dividendos, dashboard de estatísticas e utilitários de mapeamento. O pedido é criar uma versão em Rust com o mesmo comportamento, manter o Python e comparar desempenho. Estas perguntas fecham o que ainda não está decidido.

## Q1. [Produto] Quais partes da aplicação a versão Rust deve reproduzir?

A engenharia reversa mostrou quatro superfícies de uso. O porte pode cobrir só o núcleo de extração ou a aplicação inteira. Isso define o que “mesmo comportamento” significa.

A. Núcleo de extração de notas: CLI, leitura de PDF/ZIP, mapeamento de ticker, deduplicação, exportação CSV/XLSX/JSON e processamento sequencial ou paralelo local
B. O núcleo da opção A, mais a interface web de notas de corretagem (upload, progresso, preview, download)
C. Tudo o que a aplicação Python faz hoje: CLI, web de notas, extrato de dividendos por OCR, dashboard de estatísticas e utilitários de mapeamento
D. Outro recorte (descreva)
X. Other (please specify)

[Answer]: C. Tudo o que a aplicação Python faz hoje: CLI, web de notas, extrato de dividendos por OCR, dashboard de estatísticas e utilitários de mapeamento

## Q2. [Produto] Como vamos decidir que a versão Rust funciona tal qual a Python?

O objetivo é o mesmo resultado. Precisamos de um critério verificável para os testes e para a comparação.

A. Para o mesmo conjunto de PDFs e a mesma configuração, as operações exportadas (Data, Ticker, Operação, Quantidade, Preço) devem ser iguais às da versão Python
B. Além das operações iguais, os arquivos de saída (CSV/XLSX/JSON) devem ter o mesmo conteúdo útil, admitindo diferenças só de formatação irrelevante
C. Igualdade das operações e também das métricas de execução já gravadas (contagens, descartes por sobreposição, modo sequencial ou orquestrado)
X. Other (please specify)

[Answer]: B. Além das operações iguais, os arquivos de saída (CSV/XLSX/JSON) devem ter o mesmo conteúdo útil, admitindo diferenças só de formatação irrelevante

## Q3. [Produto] Qual comparação de desempenho deve sustentar a escolha entre Python e Rust?

A coleta de métricas é parte do objetivo. Sem um protocolo comum, os números não decidem.

A. Mesma máquina, mesmo conjunto de PDFs, mesma configuração (sequencial e orquestrado): tempo total, tempo médio por PDF e uso de memória, gravados de forma comparável nas duas versões
B. Só o tempo total de ponta a ponta no fluxo principal de extração de notas
C. Tempo total e throughput (PDFs por minuto), sem exigir memória
X. Other (please specify)

[Answer]: A. Mesma máquina, mesmo conjunto de PDFs, mesma configuração (sequencial e orquestrado): tempo total, tempo médio por PDF e uso de memória, gravados de forma comparável nas duas versões. Complemento: você não precisa se preocupar com isso agora. Basta garantir que as métricas continuem a ser geradas, adicionando a informação de que passaram a serem geradas ou pela aplicação em Python ou pela refeita em Rust, assim poderemos comparar os logs de execução posteriormente

## Q4. [Desenvolvedor] Onde a versão Rust deve viver no repositório?

O Python original precisa permanecer. A organização do código afeta build, testes e a comparação lado a lado.

A. No mesmo repositório, em uma pasta própria (por exemplo `rust/`), com o Python intacto em `src/`
B. No mesmo repositório, substituindo gradualmente módulos, mas mantendo o Python executável até a comparação
C. Em outro repositório
X. Other (please specify)

[Answer]: A. No mesmo repositório, em uma pasta própria (por exemplo `rust/`), com o Python intacto em `src/`
