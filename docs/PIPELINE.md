# O caminho de um PDF

Este documento segue um arquivo do início ao fim. Os nomes entre parênteses são as funções onde
cada passo acontece.

```mermaid
sequenceDiagram
    participant CLI as main.py
    participant ISO as isolation.py
    participant P as Pipeline
    participant L as LayoutReader
    participant V as validação
    CLI->>ISO: lote --isolar (um processo por PDF)
    ISO->>P: process(arquivo) com RLIMIT_AS e prazo
    P->>P: verify_file + count_pages
    loop cada página
        P->>P: classify_page
        alt digitalizada / mista / texto quebrado
            P->>P: OCR (com nova tentativa filtrada se a confiança for baixa)
        end
        P->>L: read(palavras)
        L-->>P: linhas, valores sem dono, metadados
        opt dúvida e --ia (claude ou gemini)
            P->>P: segunda leitura com IA + reconciliação
        end
    end
    P->>P: identidade, erratas, promoções, normalização
    P->>V: validate
    V-->>P: itens valid / needs_review
    P-->>CLI: ExtractionResult (ou FailedDocument)
```

## 1. Ingestão (`ingestion/validation.py: verify_file`)

1. O caminho é resolvido e precisa ficar dentro da pasta de entrada (`resolve_inside`); links
   simbólicos para fora e `../` são recusados.
2. Extensão `.pdf`, assinatura `%PDF-` nos primeiros bytes e tamanho máximo (`limits.max_file_bytes`,
   50 MB) são conferidos **antes** de abrir com qualquer biblioteca.
3. O SHA-256 do arquivo vira o `document_id` (16 primeiros caracteres): o mesmo arquivo sempre tem
   o mesmo id, o que facilita auditoria e reprocessamento.
4. Número de páginas (`count_pages`) contra `limits.max_pages`. PDF criptografado ou truncado gera
   `InvalidDocumentError` com a causa preservada.

## 2. Leitura e classificação (`ingestion/reader.py`, `classification/pages.py`)

Para cada página, o pdfplumber dá as palavras com caixa, fonte e se estão riscadas (uma linha
horizontal atravessando o meio da palavra). Páginas giradas em 90° são lidas a partir dos
caracteres e transpostas para a orientação de leitura.

A página é classificada:

| tipo | regra | leitura |
|---|---|---|
| `native_text` | tem texto e pouca imagem | palavras do PDF |
| `scanned` | quase só imagem | OCR na página inteira |
| `mixed` | texto e uma imagem grande | texto nativo fora das imagens + OCR dentro delas |
| `broken_text` | mais de 10% dos glifos sem Unicode | OCR |
| `empty` | nada | vira aviso `page_without_items` |

## 3. OCR (`extraction/ocr.py`)

A página é renderizada com o pdfium a 300 dpi (limite de pixels em `limits.max_render_pixels`),
a orientação é detectada pelo Tesseract e as palavras voltam em pontos do PDF, com a confiança de
cada uma. Se a confiança média ficar abaixo de 0,75, o motor tenta de novo com um filtro de mediana
3×3 e **fica com a leitura melhor** (aplicar o filtro sempre piorava páginas boas). Símbolos soltos
de baixa confiança são descartados, menos os que têm cara de preço.

## 4. Leitura do layout (`extraction/layout_reader.py`)

1. **Linhas**: palavras agrupadas pela posição vertical, com tolerância relativa à altura da letra.
2. **Erratas e notas**: um bloco que começa com um título do vocabulário ("Errata", "Correção") e
   segue com marcadores é separado (`_take_corrections`); notas de rodapé com `*` também.
3. **Colunas de página** (`regions.py`): se existe uma calha vertical que atravessa a página com
   linhas de preço dos dois lados, a página é cortada no meio da calha.
4. **Blocos**: dentro de cada região, um cabeçalho novo no meio da página abre um bloco novo
   (duas tabelas empilhadas).
5. **Tabela ou lista**: um bloco com cabeçalho e várias colunas de valor é lido como tabela
   (`table_reader.py`); sem isso, como lista ("Produto ....... R$ 1.234,00", `list_reader.py`).

### Como a tabela é lida (`table_reader.py`)

- **Colunas de valor**: palavras com cara de preço (ou marcas como "—" e "sob consulta") agrupadas
  pela borda direita.
- **Cabeçalho**: a linha (ou as duas linhas) de rótulos curtos logo acima da primeira linha de valor.
  Rótulos que o OCR grudou são separados pela posição das colunas de valor.
- **Papel de cada coluna de texto**: código (pelo conteúdo, ex. `SOF-02`, não pelo nome), produto,
  atributo de variação, dimensões, observação, ou coluna numérica que não é preço (Qtd., IPI).
  O nome da coluna de preço vira uma variação ("Grade 1", "Couro").
- **Valores sem dono**: um número com cara de preço que nenhuma linha usou vira uma pendência
  (`unresolved`) em vez de sumir.

## 5. Interpretação (`interpretation/`)

- **Identidade** (`identity.py`): linha de continuação sem nome herda o produto da linha de cima,
  inclusive da página anterior quando a tabela continua com a mesma estrutura. Vem com
  `origin = inferred` e o aviso informativo `inherited_product`.
- **Ajustes** (`adjustments.py`):
  - Errata "o preço do X passa a ser Y": aplica Y como `inferred`, mantém o impresso em `raw` e
    manda à conferência (`correction_applied`). Se não achar o item, `correction_not_matched`.
  - Preço riscado com nota de promoção: o item promocional ganha `valid_until`, e um item com o
    preço cheio passa a valer no dia seguinte.
  - "Sai de linha em DD/MM/AAAA": `valid_until` e aviso `discontinued`.
- **Metadados** (`metadata.py`): fornecedor (título em fonte maior), número da tabela, vigência e
  condições comerciais numeradas.

## 6. Normalização e validação

`normalization/money.py` lê o número conforme o formato que predomina no documento
(`1.234,56` ou `1,234.56`). Um valor sem centavos ou de formato ambíguo recebe aviso.

`validation/rules.py` aplica, nesta ordem:

| regra | o que pega |
|---|---|
| `check_outliers` | preço fora de [mediana ÷ 3, mediana × 3] das variações do mesmo produto (ex.: 1.389 onde as outras grades custam 13.890) |
| `check_document_outliers` | preço fora de [mediana ÷ 50, mediana × 50] do documento (ex.: um "0,01" vindo de texto injetado) |
| `check_ocr_confidence` | menor confiança entre preço, nome, código e variação abaixo de 0,50 |
| `check_duplicates` | mesmo produto e variação duas vezes |
| `check_missing_identity` | preço sem nome nem código |

`finalize` marca `needs_review` todo item com aviso de severidade `warning` ou `error`, ou sem preço legível.

## 7. Saída (`output/writers.py`)

- JSON no contrato 1.0.0 ([DATA_CONTRACT.md](DATA_CONTRACT.md)).
- Planilha: **Itens** (tudo), **Conferência** (só o que precisa de olho humano, com o motivo),
  **Pendências** (valores sem dono), **Documento** (metadados e métricas). Toda célula de texto é
  gravada como texto, então um "=SOMA(...)" vindo do PDF não vira fórmula.

## Erros

| situação | o que acontece |
|---|---|
| arquivo inválido, grande demais, criptografado | `InvalidDocumentError`/`LimitExceededError`; o documento vira `FailedDocument`, o lote segue |
| uma página falha no OCR | aviso `page_failed` naquela página; as outras seguem |
| IA com erro transitório (429, 5xx, rede) | o SDK tenta de novo com espera exponencial, no máximo `llm.max_retries` vezes; esgotou, vira `TransientLlmError` e a página fica com a leitura geométrica e um aviso `page_failed` |
| chave da IA ausente, inválida ou sem permissão | `ConfigurationError`: o documento para com uma mensagem clara (código de saída 2), em vez de falhar página por página |
| IA recusa, corta por tamanho ou devolve JSON inválido | `LlmError` sem nova tentativa (não é transitório); a página fica com a leitura geométrica e um aviso `page_failed` |
| processo isolado estoura memória ou prazo | o processo é morto; o documento vira `FailedDocument` com o motivo |
