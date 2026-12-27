# Regras: leitura de imagens em Rust no Mac e no Linux (U4)

Fontes: [requisitos](../../../inception/requirements-analysis/requirements.md) (`requirements`), [decisões](../../../inception/domain-design/decisions.md), [contratos](../../../inception/contract-design/contract-summary.md) (`contract-summary`), [histórias](../../../inception/user-stories/stories.md) (`stories`), [teste rápido](../spike-rapidocr.md) e [respostas](functional-design-questions.md).

```yaml
rules:
  - {id: BR1.1, category: policy, applies_to: leitura no Mac e no Linux, trigger: imagem enviada, source: FR6.1,
     statement: "A leitura usa os mesmos modelos do RapidOCR da versão Python, dentro do programa e sem serviço externo",
     logic: "Converter a imagem para RGB e rodar detecção e reconhecimento PP-OCRv6 small e o classificador de orientação PP-OCRv4 (cls_mobile), como o Python, com o ONNX Runtime 1.23.2 em todos os Macs e Linux e a configuração ppocr_v6_small da biblioteca", violation: "resultado diferente do Python"}
  - {id: BR1.2, category: calculation, applies_to: texto lido, trigger: fim da leitura, source: FR6.1,
     statement: "O texto é montado na mesma ordem do Python",
     logic: "Descartar linhas vazias; ordenar de cima para baixo e da esquerda para a direita; uma linha por trecho", violation: "lançamentos agrupados errado"}
  - {id: BR1.3, category: constraint, applies_to: lançamentos, trigger: imagens de exemplo, source: FR6.1,
     statement: "image 01 e image 02 produzem os mesmos lançamentos nas duas versões",
     logic: "Comparar com o resultado do Python escrito dentro do próprio teste (arquivos .json fora de aidlc/ não são versionados). A data Hoje da image 02 vira um marcador que o teste troca pela data da execução; as demais são fixas. SE a interpretação em Rust diferir ENTÃO corrigir a interpretação em Rust", violation: "datas, ativos ou valores diferentes"}
  - {id: BR2.1, category: constraint, applies_to: falha de leitura, trigger: leitura não pode ser feita, source: FR6.2,
     statement: "Falha de leitura vira erro com o motivo, nunca zero registros",
     logic: "Arquivos ausentes, hash errado, biblioteca que não carrega, sistema sem suporte ou erro do motor: devolver erro. Imagem inválida: texto começa com 'Imagem inválida'. Imagem lida sem lançamentos: sucesso com zero", violation: "falha que parece imagem vazia"}
  - {id: BR2.2, category: policy, applies_to: preparação ausente, trigger: arquivos não encontrados, source: FR6.2,
     statement: "A mensagem diz o que rodar",
     logic: "Citar o comando de preparação e a pasta procurada. Depois de preparar, a próxima leitura funciona sem reiniciar", violation: "pessoa sem saber o que fazer"}
  - {id: BR2.3, category: constraint, applies_to: Windows, trigger: leitura no Windows, source: FR6.2,
     statement: "O Windows continua com o leitor do sistema, também sem esconder falhas",
     logic: "Erro do leitor do Windows é devolvido; texto vazio lido com sucesso é zero registros", violation: "falha silenciosa no Windows"}
  - {id: BR3.1, category: constraint, applies_to: preparação, trigger: comando de preparação, source: NFR7,
     statement: "Só entra o que vem de origem oficial e confere o hash",
     logic: "Modelos: endereços e hashes publicados pelo pacote Python rapidocr. ONNX Runtime: releases oficiais da Microsoft. Baixar para arquivo temporário, conferir SHA-256 e só então pôr no lugar. SE falhar ENTÃO apagar o temporário, informar e sair com erro", violation: "arquivo adulterado ou pela metade em uso"}
  - {id: BR3.2, category: policy, applies_to: preparação, trigger: comando repetido, source: FR6.1,
     statement: "Rodar de novo não baixa o que já está certo",
     logic: "SE o arquivo existe e confere ENTÃO pular", violation: "download repetido"}
  - {id: BR3.3, category: constraint, applies_to: biblioteca ajustada, trigger: compilação, source: ADR-004,
     statement: "A cópia ajustada da biblioteca é pequena e rastreável",
     logic: "Guardar em rust/vendor/rapidocr-core com a licença Apache-2.0 e uma nota com a versão de origem e a única mudança: retirar a exigência api-24. Ligar por path, só fora do Windows", violation: "cópia sem origem conhecida"}
```
