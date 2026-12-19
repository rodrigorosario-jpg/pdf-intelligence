# Changelog

Formato de [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões em [SemVer](https://semver.org/lang/pt-BR/).
O contrato de dados tem versão própria (`contract_version`), ver [docs/DATA_CONTRACT.md](docs/DATA_CONTRACT.md).

## [0.2.0] - 2026-12-19

### Adicionado
- Segunda leitura com o Gemini (Google AI Studio): `--ia gemini` ou `llm.provider = "gemini"`.
- `--ia` aceita o provedor (`claude` ou `gemini`); sem valor, usa o da configuração.
- Comando `pdf-intel comparar`: lê todas as páginas com layout e com IA e mostra, página a página,
  onde concordam, divergem ou só uma achou o item.
- Leitura do arquivo `.env` da pasta atual, sem sobrescrever o ambiente e sem registrar valores.
- `benchmarks/evaluate.py --ia` mede a leitura com IA contra o gabarito.
- Roteiro de demonstração (`docs/DEMO.md`).

### Alterado
- O extrator da IA passou a se chamar `llm:claude` ou `llm:gemini` na origem dos campos.
- A reconciliação casa um item quando o produto é o mesmo e uma lista de variações contém a outra
  (a IA às vezes repete o rótulo da coluna de preço como variação), desde que haja um só candidato.
- O processo isolado (`--isolar`) recebe a configuração já com as escolhas da linha de comando.
- Chave de IA inválida ou sem permissão para o documento com erro de configuração (código 2).

### Removido
- `llm.pages_per_call`, que não era usado (a IA lê sempre uma página por chamada).

## [0.1.0] - 2026-12-19

Primeira versão, que substitui o protótipo do case.

### Adicionado
- Motor em 7 camadas (ingestão, classificação, extração, interpretação, normalização, validação, saída)
  baseado na geometria das palavras, sem layout fixo.
- OCR com Tesseract para páginas digitalizadas, mistas e com texto quebrado, com nova tentativa filtrada
  quando a confiança é baixa.
- Leitura de páginas giradas, duas e três colunas de página, tabelas empilhadas, cabeçalho em duas linhas,
  listas com pontilhado, colunas de observação e colunas numéricas que não são preço.
- Erratas, promoções com preço riscado, itens fora de linha e herança do nome do produto entre linhas e páginas.
- Contrato de dados 1.0.0 com origem, confiança, página, caixa e evidência por campo, e JSON Schema.
- Planilha com abas Itens, Conferência, Pendências e Documento, sem fórmulas.
- Segunda leitura opcional com o Claude, só nas páginas com dúvida, reconciliada com a leitura geométrica.
- Isolamento por processo com limite de memória e tempo; lote que continua quando um PDF falha.
- Logs estruturados em JSON sem conteúdo do documento.
- Benchmark com 37 documentos e gabarito, comparação sem regressão e calibração do limiar de OCR.
- 130 testes (unidade, integração, regressão, segurança), CI com lint, tipagem, auditoria de dependências,
  benchmark e imagem Docker.
