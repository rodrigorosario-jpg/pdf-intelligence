# Decisões técnicas

Cada decisão tem o contexto, o que foi escolhido, as alternativas e o custo. Números vêm de
`benchmarks/reports/`.

## D1. Ler a geometria das palavras, não as tabelas detectadas

**Contexto.** O protótipo usava `extract_tables()` do pdfplumber e quebrava em 26 de 29 documentos
(F1 0,159): só funcionava com tabela de linhas desenhadas e com o cabeçalho esperado.

**Decisão.** Trabalhar com palavras e caixas. Colunas de valor são achadas pelo alinhamento à
direita de números com cara de preço; o cabeçalho, pela linha de rótulos curtos acima delas.
Limiares relativos à altura da letra.

**Alternativas.** Modelos de detecção de tabela (Table Transformer, Camelot): mais pesados, e
ainda dependem de achar uma "tabela" visual, o que listas pontilhadas e cartões não têm. Só IA:
cara por página, lenta, sem rastreabilidade de caixa, e sujeita a injeção.

**Custo.** Mais código de heurística, que precisa de benchmark para não regredir (por isso o CI
roda o benchmark e falha se piorar).

## D2. O vocabulário é dado

Nomes de coluna, marcas de "sob consulta", títulos de errata e palavras de promoção ficam em
`defaults/vocabulary.toml`. Um fornecedor com "Vlr. Unit." ou outro idioma não pede código novo.
O papel de **código de produto** é decidido pelo conteúdo (`SOF-02`, `ACÁ-39`), não pelo nome da
coluna, porque "Item", "Ref." e "SKU" significam coisas diferentes em fornecedores diferentes.

## D3. Contrato com origem por campo, e nunca inventar

Cada campo diz se foi extraído, normalizado, inferido ou não encontrado, com página, caixa e
evidência. A alternativa (planilha plana com produto, variação e preço) é mais simples, mas não
deixa a pessoa que confere saber **por que** um valor está ali. O custo é um JSON maior; a planilha
continua plana para quem só quer os preços.

## D4. Conferência humana como saída de primeira classe

O objetivo não é acertar 100% sozinho; é **nunca errar em silêncio**. Tudo o que tem dúvida vai para
a aba Conferência com o motivo. A métrica principal ao lado do F1 é a taxa de erro silencioso
(errado e marcado como válido), hoje 0,0 nos 37 documentos.

## D5. Limiar de confiança do OCR calibrado, não chutado

Com 326 itens lidos por OCR (16 errados), olhar só a confiança do preço pegava 0 de 16 erros até
0,75. Usando a **menor confiança entre preço, nome, código e variação**:

| limiar | erros pegos | certos mandados à conferência |
|---|---|---|
| 0,50 | 12/16 | 31/310 (10%) |
| 0,80 | 14/16 | 57/310 (18%) |
| 0,90 | 16/16 | 148/310 (48%) |

Escolhido 0,50: pega 75% dos erros com 10% de trabalho extra. Os 4 erros restantes são pegos por
outras regras do item: o erro silencioso medido é zero. Relatório:
`benchmarks/reports/calibracao_ocr.md` (`python benchmarks/calibrate_ocr.py`).

## D6. Filtro de ruído no OCR só quando a leitura é ruim

Um filtro de mediana 3×3 levou uma digitalização ruidosa de 27 para 89 de 94 preços certos. Aplicado
sempre, ele **piorou** a página 5 da amostra real (o cabeçalho deixou de ser lido; o teste de
regressão pegou). Decisão: aplicar só quando a confiança média está abaixo de 0,75 e ficar com a
melhor das duas leituras. Custo: até o dobro de tempo de OCR nessas páginas.

## D7. pdfium para renderizar, não `pdftoppm`

`pypdfium2` vem como roda Python, sem binário do sistema, e permite checar o tamanho em pixels antes
de renderizar (defesa contra bomba de pixels). `pdf2image` exigiria o poppler instalado e não dá
esse controle.

## D8. IA como segunda leitura, não como motor principal

O Claude (`claude-opus-5-5`, pensamento adaptativo, saída estruturada estrita) entra por padrão só
nas páginas com dúvida (modo `fallback`), ou em todas (modo `always`). As duas leituras são
reconciliadas e as discordâncias vão para conferência. Motivos: custo e tempo por página, preço
rastreável à caixa no PDF, e não deixar um documento malicioso decidir o valor sozinho. A chamada usa
o `fallbacks` do lado do servidor para recusas. **Ainda não medido contra a API real.**

## D9. Isolamento por processo, opcional

`--isolar` roda cada PDF num processo `spawn` com teto de memória e prazo. É opcional porque cada documento
paga a subida de um interpretador novo. Com isolamento, o Tesseract roda com
`OMP_THREAD_LIMIT=1`: sem isso, 4 processos × 4 threads disputavam a CPU e um lote de teste foi de
12 s para 2 min 13 s.

## D10. Configuração padrão dentro do pacote

`defaults/*.toml` vão no pacote instalado (`package-data`), então `pip install` já traz tudo e o
Docker não precisa copiar pastas soltas. Sobrescritas por arquivo ou variável `PDFI_<SEÇÃO>__<CHAVE>`;
chaves desconhecidas são recusadas (`extra="forbid"`), para um erro de digitação não passar calado.

## D11. Dependências travadas

`requirements-lock.txt` (gerado com `uv pip compile`, com os extras de desenvolvimento) fixa as
versões usadas no CI. A imagem usa `requirements-runtime.txt`, só com o necessário para rodar, gerado
a partir do primeiro (`-c requirements-lock.txt --generate-hashes`) e instalado com `--require-hashes`.
`scripts/check_structure.py` falha se os dois divergirem.
Motivo concreto: o Pydantic 2.14 passou a gerar um `pattern` a mais no schema de `Decimal`, o que
quebrava o teste de contrato entre ambientes. O `pyproject.toml` mantém faixas compatíveis para quem
usa a biblioteca.

## D12. Metodologia de avaliação honesta

- Os PDFs sintéticos são gerados por código (`benchmarks/generate_dataset.py`) com gabarito,
  semente fixa e modelos de layout separados em **dev** (usados durante o desenvolvimento),
  **holdout** e **holdout2** (escondidos).
- O holdout 1 foi rodado às cegas uma vez (F1 0,227). As falhas foram corrigidas de forma genérica,
  e a partir daí ele **conta como contaminado**.
- O holdout 2 foi escrito depois dessas correções, com layouts novos (catálogo em inglês, tabela
  larga sem código com coluna de observação, digitalização larga, três colunas de página), e rodado
  às cegas uma vez: F1 0,853, zero quebras, erro silencioso 0,137. Todos os erros vinham da coluna
  "Obs." entrando na variação; os preços estavam certos. Depois da correção (papel `NOTE` para
  colunas de observação), 1,0. Esse 1,0 também é pós-correção.
- Um defeito do próprio gerador (pontilhado sobreposto ao preço em um layout) foi corrigido; os
  gabaritos existentes foram conferidos por hash e não mudaram.
- Os conjuntos holdout não entram nos testes automatizados, para continuarem úteis como medida.

O próximo passo para uma medida de generalização confiável é um conjunto de tabelas reais de
fornecedores, com gabarito feito por uma pessoa, que nenhum código tenha visto.

## D13. Gemini como segundo provedor

**Contexto.** A pessoa responsável tem uma chave gratuita do Google AI Studio e precisa demonstrar o
protótipo com IA.

**Decisão.** `extraction/gemini.py`, com o mesmo prompt de sistema, o mesmo modelo de resposta
(`LlmPage`) e a mesma conversão (`to_extraction`) do Claude. Escolha por `--ia gemini` ou
`llm.provider = "gemini"`. Modelo padrão `gemini-3.8-flash` (tem cota gratuita); troca por
`llm.gemini_model`.

**Detalhes que só apareceram ao chamar a API.** O esquema convertido pelo SDK (`response_schema`)
leva `additional_properties`, que a API recusa (HTTP 400); por isso o pedido usa
`response_json_schema` com o JSON Schema do Pydantic. E o SDK fecha a conexão se só `client.models`
for guardado; o adaptador guarda o `Client`.

**Custo.** Duas integrações para manter. No plano gratuito, o conteúdo pode ser usado pelo Google,
então serve para demonstração e para PDFs fictícios, não para tabelas reais de fornecedor.

**Raciocínio do Gemini (20/12/2026).** Sem configuração, o modelo usa o raciocínio padrão dele, e
cada página levava de 90 a 170 s. Medido no PDF do case: `thinking_level` LOW leu as págs. 2 (45
preços) e 5 (escaneada) igual ao padrão, em 21 s e 5 s contra 168 s e 21 s. MINIMAL é recusado pela
API (HTTP 400). Na pág. 4, LOW transformava o preço riscado e a errata em linhas extras; MEDIUM
(64-74 s) e HIGH (151-176 s) liam os 22 preços impressos. Uma regra no prompt de sistema ("preço
riscado e quadro de correções não viram linhas") fez LOW ler os mesmos 22, em 15-21 s, em duas
repetições. O padrão passou a `llm.gemini_thinking = "low"`.

## D14. Imagem em dois estágios, sem ferramentas de build

O estágio `build` cria um ambiente virtual em `/opt/venv` com o lock da imagem e o pacote; o estágio
final copia só esse ambiente e instala o Tesseract. A imagem não leva código-fonte, testes, ferramentas
de desenvolvimento (pytest, ruff, mypy, reportlab, pip-audit) nem o `pip`. A medida: as dependências
Python caíram de 297 MB para 165 MB. Sem o `pip`, também saem as bibliotecas vendorizadas dele, onde o
Trivy apontava 5 falhas altas com correção (msgpack, urllib3, setuptools).

A base é fixada por digest (`python:3.13-slim-bookworm@sha256:...`), para o build ser reproduzível; a
troca é deliberada, junto com o lock. Os pacotes do Debian (Tesseract) não são fixados por versão: o
digest da base já trava a versão do Debian e as correções de segurança entram a cada build.

Não há `HEALTHCHECK` nem política de reinício: o contêiner é um comando em lote (`docker compose run
--rm`), que termina com o código de saída do `pdf-intel`. Não há serviço para checar nem para religar.
Também não há imagem separada para desenvolvimento ou teste: os testes rodam fora do contêiner, no CI,
e o compose tem dois serviços de produção, sem rede (`extrator`) e com IA (`extrator-ia`).
