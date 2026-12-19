# Changelog

Formato de [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões em [SemVer](https://semver.org/lang/pt-BR/).
O contrato de dados tem versão própria (`contract_version`), ver [docs/DATA_CONTRACT.md](docs/DATA_CONTRACT.md).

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
