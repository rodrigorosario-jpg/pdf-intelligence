# Changelog

Formato de [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões em [SemVer](https://semver.org/lang/pt-BR/).
O contrato de dados tem versão própria (`contract_version`), ver [docs/DATA_CONTRACT.md](docs/DATA_CONTRACT.md).

## [Não lançado]

### Alterado
- Planilha: a aba Itens fica com código, produto, variação, preço, disponibilidade, validade e status;
  página, texto impresso, evidência e ID vão para a aba Conferência. Datas em DD/MM/AAAA.
- Gemini calibrado no PDF do case: `llm.gemini_thinking = "low"` e uma regra no prompt para preço
  riscado e errata. O documento inteiro cai de 334 s para ~75 s, com as mesmas 105 leituras.
- `google-genai >= 3.12`.

### Corrigido
- Conexão derrubada pelo servidor do Gemini é repetida até `max_retries`, em vez de perder a página.

## [0.3.1] - 2026-12-20

Auditoria de contêiner e de código. O resultado da extração é idêntico ao da 0.3.0 nos 37 documentos.

### Alterado
- Dockerfile em dois estágios, com a base fixada por digest. A imagem não leva ferramentas de
  desenvolvimento, código-fonte nem o `pip` (dependências de 297 MB para 165 MB).
- Lock próprio da imagem (`requirements-runtime.txt`), com hashes; o CI confere se bate com o lock de
  desenvolvimento.
- `docker-compose.yml`: serviço `extrator` sem rede e sem chaves; serviço `extrator-ia`, com rede, é o
  único que lê o `.env`. `/tmp` com teto de 512 MB.
- A leitura com o Claude foi para `extraction/claude.py`; `extraction/llm.py` ficou só com o que vale
  para qualquer modelo (prompt, esquema da resposta, conversão), e o Gemini não depende mais do
  módulo do Claude.
- `pipeline.py` e `table_reader.py`: funções longas divididas em partes com nome (sem mudar regra).

### Adicionado
- `.dockerignore` no modelo de lista permitida.
- No CI: conferência do usuário sem privilégios, da ausência do `pip` e varredura da imagem com o Trivy.

### Removido
- Código sem uso: `tokens.has_money` e `writers.FORMULA_PREFIXES` (a proteção contra fórmula na
  planilha continua, pelo tipo de célula texto, e tem teste).

## [0.3.0] - 2026-12-20

### Alterado
- Licença: de MIT para PolyForm Strict 1.0.0 (só usos não comerciais, sem modificar nem distribuir),
  com a permissão de avaliação em processo seletivo de `AVALIACAO.md`. As versões 0.1.0 e 0.2.0
  continuam sob a MIT para quem as obteve.
- Cabeçalho de licença e titularidade em todos os arquivos Python (só comentários; nenhuma mudança
  de comportamento).
- O benchmark compara com a referência conjunto a conjunto, para funcionar com ou sem a amostra privada.
- O teste da imagem Docker no CI extrai um PDF sintético.
- Nomes de produtos nos testes e na documentação trocados por nomes neutros.

### Adicionado
- `NOTICE` (titularidade e o que é de terceiros) e `AVALIACAO.md`.
- Seção "Licença e condições de uso" no README.
- O CI confere a licença, os cabeçalhos e que nenhum PDF esteja versionado.

### Removido
- O PDF de exemplo do case e o seu gabarito, que pertencem a quem enviou o desafio. Eles continuam
  no histórico do Git, que foi preservado. Os testes da amostra real rodam só se ela estiver em
  `benchmarks/datasets/privado/` (pasta ignorada).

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
