# Contrato de dados (versão 1.0.0)

A saída é um `ExtractionResult` (Pydantic, em `src/pdf_intelligence/core/contract.py`). O JSON
Schema gerado está em [`schema/extraction_result.schema.json`](schema/extraction_result.schema.json)
e é conferido no CI: se o modelo mudar e o schema não for regenerado (`pdf-intel esquema`), o build falha.

## Princípio

**Todo campo diz de onde veio.** Nenhum campo é preenchido por suposição sem dizer que é suposição,
e nenhum campo ausente recebe um valor padrão que pareça real.

Cada campo extraído é um `FieldValue`:

| atributo | tipo | significado |
|---|---|---|
| `value` | tipo do campo ou `null` | valor final, já normalizado |
| `raw` | texto ou `null` | como estava escrito no documento |
| `origin` | enum | `extracted`, `normalized`, `inferred` ou `not_found` (abaixo) |
| `confidence` | 0–1 ou `null` | confiança do OCR ou da IA; `null` quando o texto veio do próprio PDF |
| `source.page` | inteiro | página (começa em 1) |
| `source.extractor` | texto | quem leu: `layout:table`, `layout:list`, `llm:claude`, `llm:gemini`, `metadata` ou `notes` (errata e notas de rodapé). A página diz em `pages[].extractors` se houve OCR |
| `source.bbox` | 4 números ou `null` | caixa no PDF (x0, topo, x1, base, em pontos) |
| `source.evidence` | texto ≤ 300 | trecho que sustenta o valor |

### Origem

| `origin` | quando | exemplo |
|---|---|---|
| `extracted` | o texto foi copiado como está | código `JAT-02` |
| `normalized` | o texto foi convertido sem mudar o sentido | `"12.950,00"` → `12950.00`; `"220x95x80"` → `"220 × 95 × 80"` |
| `inferred` | o valor foi deduzido de outro lugar do documento | nome herdado da linha de cima; preço trocado pela errata |
| `not_found` | o documento não tem a informação | `value` e `raw` nulos, sem fonte |

## Item de preço (`PriceItem`)

| campo | tipo | observação |
|---|---|---|
| `item_id` | texto | `<document_id>-<sequência>`, estável para o mesmo arquivo |
| `product_code` | `FieldValue[str]` | |
| `product_name` | `FieldValue[str]` | |
| `product_description` | `FieldValue[str]` | inclui colunas de observação |
| `variation` | lista de `{name, value}` | cada dimensão da variação, com o nome como no documento ("Configuração", "Grade 2", "Size") |
| `variation_label` | texto | as variações juntas, para leitura humana |
| `dimensions` | `FieldValue[str]` | |
| `price` | `FieldValue[Decimal]` | serializado como texto (`"12950.00"`) para não perder precisão |
| `currency` | texto | `BRL` por padrão |
| `availability` | enum | `priced`, `on_request` ("sob consulta"), `unavailable` ("—"), `unreadable` (tinha algo, mas não deu para ler) |
| `valid_from`, `valid_until` | `FieldValue[date]` | promoções, itens fora de linha, preço cheio depois da promoção |
| `validation_status` | enum | `valid` ou `needs_review` |
| `issues` | lista de `Issue` | motivos, com código, severidade, mensagem e página |

Um item com `availability` diferente de `priced` tem `price.value = null`. O motor não coloca zero.

## Problemas (`Issue`)

| severidade | efeito |
|---|---|
| `info` | só registra (ex.: nome herdado) |
| `warning` | o item vai para conferência (`needs_review`) |
| `error` | falha de página ou documento |

Códigos (`IssueCode`):

| código | severidade típica | quando |
|---|---|---|
| `price_outlier` | warning | preço fora da curva na linha do produto ou no documento |
| `price_ambiguous_format` | warning | separador que pode ser milhar ou centavos |
| `price_without_cents` | warning | "2.350" sem centavos numa tabela que usa centavos |
| `price_unreadable` | warning | havia algo na célula, mas não é preço |
| `low_ocr_confidence` | warning | algum campo do item veio do OCR com confiança < 0,50 |
| `correction_applied` | warning | errata aplicada; o impresso fica em `raw` |
| `correction_not_matched` | warning | errata sem item correspondente (vai para o documento) |
| `promotion` | info / warning | info quando a nota explica a promoção (com `valid_until`); warning quando há preço riscado sem nota |
| `discontinued` | info | item sai de linha (com `valid_until`) |
| `duplicate_item` | warning | mesmo produto e variação repetidos |
| `extractors_disagree` | warning | leitura geométrica e IA deram preços diferentes |
| `single_extractor_only` | warning | só uma das duas leituras achou o item |
| `inherited_product` | info | nome herdado de outra linha |
| `unassigned_value` | warning | preço sem nome nem código, ou valor com cara de preço sem item |
| `page_failed` | warning | OCR ou IA falhou numa página |
| `page_without_items` | warning | página sem nenhum item |
| `change_vs_previous`, `invalid_date` | — | reservados; ainda não emitidos |

## Documento

`ExtractionResult` tem também:

- `contract_version`, `run_id`, `generated_at`;
- `document`: `document_id` (SHA-256 truncado), `file_name`, `sha256`, `page_count`,
  `supplier`, `table_number`, `effective_date` (todos `FieldValue`), `conditions`, `notes`;
- `pages`: tipo, leitores usados, itens e tempo de cada página;
- `unresolved`: valores com cara de preço que nenhum item usou, com página e caixa;
- `issues`: problemas do documento (erratas sem par, páginas que falharam);
- `metrics`: itens, válidos, para conferência, sem preço, pendências e tempo por etapa.

Um documento que não pôde ser lido vira `FailedDocument` (`file_name`, `error_type`, `message`).

## Exemplo (um item da amostra real, encurtado)

```json
{
  "item_id": "fde2c2e6-0006",
  "product_code": {"value": "JAT-02", "raw": "JAT-02", "origin": "extracted",
                   "source": {"page": 2, "extractor": "layout:table", "bbox": [36.9, 171.3, 64.3, 179.8]}},
  "product_name": {"value": "Sofá Jatobá", "origin": "inferred", "...": "..."},
  "variation": [
    {"name": "Configuração", "value": {"value": "3 lugares", "origin": "extracted"}},
    {"name": "Coluna de preço", "value": {"value": "Grade 1", "origin": "extracted"}}
  ],
  "variation_label": "3 lugares · Grade 1",
  "dimensions": {"value": "220 × 95 × 80", "origin": "normalized"},
  "price": {"value": "12950.00", "raw": "12.950,00", "origin": "normalized",
            "source": {"page": 2, "evidence": "Sofá Jatobá | 3 lugares · Grade 1 | 12.950,00"}},
  "currency": "BRL",
  "availability": "priced",
  "valid_from": {"value": null, "origin": "not_found"},
  "validation_status": "valid",
  "issues": [{"code": "inherited_product", "severity": "info",
              "message": "Nome do produto herdado da linha anterior (página 2)", "page": 2}]
}
```

## Versão

Segue SemVer, no campo `contract_version`:

- **patch**: texto de mensagem, descrição de campo;
- **minor**: campo opcional novo, valor novo de enum, código novo de `Issue` (consumidores devem
  aceitar valores de enum que não conhecem);
- **major**: campo removido ou renomeado, tipo trocado, significado mudado.

Os modelos usam `extra="forbid"`: um campo que não está no contrato não sai no JSON por acidente.
