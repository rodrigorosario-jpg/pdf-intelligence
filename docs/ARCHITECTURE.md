# Arquitetura

## Visão geral

O sistema é uma biblioteca Python com uma linha de comando fina por cima. Cada camada tem uma
responsabilidade e conversa com a próxima por tipos explícitos (dataclasses internas e modelos
Pydantic na saída). Nenhuma camada conhece um fornecedor específico: o conhecimento de domínio
(nomes de coluna, marcas de indisponibilidade, títulos de errata) é **dado**, em
`defaults/vocabulary.toml`, não código.

```mermaid
flowchart LR
    PDF[/PDF não confiável/] --> ING[1. Ingestão]
    ING --> CLS[2. Classificação]
    CLS -->|texto nativo| EXT[3. Extração]
    CLS -->|digitalizada, mista,<br/>texto quebrado| OCR[OCR Tesseract] --> EXT
    EXT -.->|dúvida ou modo always| LLM[Leitura com IA<br/>opcional]
    EXT --> INT[4. Interpretação semântica]
    LLM -.-> INT
    INT --> NOR[5. Normalização]
    NOR --> VAL[6. Validação]
    VAL --> OUT[7. Saída]
    OUT --> JSON[/JSON contrato 1.0.0/]
    OUT --> XLSX[/Planilha com conferência/]
```

## Camadas e módulos

| camada | pacote | responsabilidade |
|---|---|---|
| 1. Ingestão | `ingestion/validation.py`, `ingestion/reader.py` | confere extensão, assinatura `%PDF-`, tamanho, páginas, caminho; abre o PDF; extrai palavras com posição, detecta texto riscado e páginas giradas |
| 2. Classificação | `classification/pages.py` | decide o tipo da página: texto nativo, digitalizada, mista, texto quebrado (glifos sem Unicode) ou vazia |
| 3. Extração | `extraction/` | transforma palavras em linhas com papel (produto, código, variação, preço). `ocr.py` para imagem, `regions.py` separa colunas de página, `layout_reader.py` orquestra, `table_reader.py` e `list_reader.py` leem tabela e lista, `llm.py` (prompt e formato comuns a qualquer modelo), `claude.py` e `gemini.py` são a segunda leitura |
| 4. Interpretação | `interpretation/` | herda o nome do produto em linhas de continuação (`identity.py`), aplica erratas, promoções e itens fora de linha (`adjustments.py`), lê metadados do documento (`metadata.py`), reconcilia leitura geométrica e IA (`reconcile.py`) |
| 5. Normalização | `normalization/` | preço em `Decimal` com detecção do formato (`1.234,56`, `1,234.56`, `R$ 1234`), datas, texto, montagem do item do contrato |
| 6. Validação | `validation/rules.py` | preço fora da curva na linha e no documento, confiança do OCR, duplicados, item sem identidade; decide `valid` ou `needs_review` |
| 7. Saída | `output/writers.py`, `output/report.py` | JSON, planilha (sem fórmulas: todo texto é gravado como texto), JSON Schema e o relatório de comparação entre as leituras |
| Núcleo | `core/` | contrato (`contract.py`), configuração (`config.py`), erros (`errors.py`), logs estruturados (`observability.py`) |
| Orquestração | `pipeline.py`, `isolation.py`, `main.py` | encadeia as camadas, trata erro por página e por documento, isola cada PDF num processo com limites |

## Dependências entre módulos

```mermaid
flowchart TD
    main --> pipeline
    main --> isolation --> pipeline
    pipeline --> ingestion
    pipeline --> classification
    pipeline --> extraction
    pipeline --> interpretation
    pipeline --> normalization
    pipeline --> validation
    pipeline --> output
    extraction --> core
    interpretation --> core
    normalization --> core
    validation --> core
    output --> core
    ingestion --> core
```

As setas só descem. `core` não importa nada do projeto. A extração não sabe que existe validação,
e a validação não sabe como o item foi extraído: ela olha o contrato.

## Pontos de extensão

O `Pipeline` recebe as peças por injeção de dependência (`build_pipeline` monta as padrão):

```python
class OcrEngine(Protocol):  # extraction/ocr.py: motor de OCR
    def read_page(self, pdf_path: Path, page_number: int) -> list[Word]: ...


class PageReader(Protocol):  # pipeline.py: segunda leitura (hoje, a IA)
    name: str

    def read(self, pdf_path: Path, page_number: int) -> PageExtraction: ...


class MessagesClient(Protocol):  # extraction/claude.py: o pedaço do SDK que usamos
    def stream(self, **kwargs: Any) -> _Stream: ...
```

| quero... | faça |
|---|---|
| reconhecer um nome de coluna novo ("Valor Unit.") | acrescente em `vocabulary.toml`, seção `[price]`; nenhum código muda |
| outro idioma | um `vocabulary.toml` novo, passado com `--vocabulario` |
| outro motor de OCR | implemente `OcrEngine` e passe para o `Pipeline` |
| outro modelo | troque `llm.model` (Claude) ou `llm.gemini_model` (Gemini) na configuração |
| outro provedor de IA | um módulo como `extraction/gemini.py`: monta o pedido, traduz os erros e devolve `LlmPage`; `to_extraction` e a reconciliação são reaproveitados. Depois, um valor novo em `LlmProvider` |
| uma regra de validação nova | uma função em `validation/rules.py` que recebe os itens e anexa `Issue`s, chamada em `validate` (o `finalize` decide o status) |
| outro formato de saída | um escritor em `output/writers.py` que recebe `ExtractionResult` |

## Por que geometria, e não `extract_tables()`

O protótipo usava as tabelas detectadas pelo pdfplumber. Isso só funciona com tabela de linhas
desenhadas, e quebrava em 26 de 29 documentos do benchmark. O motor atual trabalha com **palavras e
suas caixas**: agrupa em linhas pela posição vertical, encontra colunas de valor pelo alinhamento à
direita dos números com cara de preço, e acha o cabeçalho acima delas. Isso funciona igual para
tabela com grade, sem grade, lista com pontilhado, duas colunas de página e texto vindo do OCR,
porque todos viram a mesma coisa: palavras com caixa. Os limiares são relativos à altura da letra,
não a pontos absolutos, para valer em qualquer tamanho de página e resolução. Mais em
[DECISIONS.md](DECISIONS.md).
