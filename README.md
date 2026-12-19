# pdf-intelligence

Extrai tabelas de preço de fornecedores a partir de PDFs **sem layout fixo** e entrega uma saída
padronizada (JSON versionado + planilha), em que cada valor diz de onde veio, com que confiança e
se precisa de conferência humana.

O motor não conhece nenhum fornecedor. Ele lê a geometria da página (posições das palavras), descobre
quais colunas têm cara de preço, acha o cabeçalho, separa blocos e colunas de página, e só depois
interpreta o conteúdo. O que não tem certeza vai para conferência; o que não encontra fica marcado
como não encontrado. **Ele nunca inventa valor para preencher um campo.**

| | protótipo inicial | esta versão |
|---|---|---|
| documentos que quebram (29 do benchmark) | 26 | 0 |
| F1 por item (29 documentos) | 0,159 | 0,991 |
| preço certo sobre o gabarito (37 documentos) | — | 0,991 |
| erro silencioso (errado e marcado como OK) | — | 0,0 |
| armadilhas mandadas à conferência | 50% | 100% |
| tempo médio por documento | 0,59 s | 0,88 s |

Os números vêm de `benchmarks/reports/` e são reproduzíveis (veja [Testes e benchmark](#testes-e-benchmark)).
A leitura em layouts nunca vistos foi medida em duas rodadas cegas; os detalhes, inclusive o que
falhou, estão em [docs/TESTING.md](docs/TESTING.md).

## Começar

Requisitos: Python 3.11 ou mais novo e o Tesseract com o idioma português.

```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr tesseract-ocr-por
# macOS
brew install tesseract tesseract-lang

python -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt   # versões travadas (as mesmas do CI)
pip install --no-deps -e .
```

Extrair um PDF:

```bash
pdf-intel extrair benchmarks/datasets/real/real_tabela_exemplo.pdf --saida saida/
# real_tabela_exemplo.pdf: 105 itens, 101 OK, 4 para conferir, 0 valores sem item
```

Gera `saida/real_tabela_exemplo.json` (contrato completo) e `saida/real_tabela_exemplo.xlsx` com as
abas **Itens**, **Conferência**, **Pendências** e **Documento**.

Processar uma pasta, um processo isolado por PDF, com limite de tempo e memória:

```bash
pdf-intel lote pasta_de_pdfs/ --saida saida/ --isolar --processos 4
```

Um PDF inválido não derruba o lote: ele vai para `saida/falhas.json` e os outros seguem.

Códigos de saída: `0` ok, `1` algum documento falhou, `2` configuração inválida, `3` documento lido
sem nenhum item (não é tratado como sucesso).

### Com Docker

```bash
mkdir -p entrada saida && cp meus_pdfs/*.pdf entrada/
docker compose run --rm extrator lote /dados/entrada --saida /dados/saida --isolar
```

O contêiner roda sem rede, com sistema de arquivos só de leitura, sem privilégios e com limite de
memória (veja `docker-compose.yml`).

### Segunda leitura com IA (opcional): Claude ou Gemini

A leitura com IA é uma **segunda opinião**, não a fonte principal. Por padrão ela entra só nas
páginas em que o motor teve dúvida (nenhum item, valor sem dono ou OCR com baixa confiança), e as duas
leituras são reconciliadas: quando discordam, o item vai para conferência. Dá para usar o Claude
(Anthropic) ou o Gemini (Google AI Studio, que tem cota gratuita).

```bash
cp .env.example .env      # e preencha GEMINI_API_KEY ou ANTHROPIC_API_KEY
pdf-intel extrair tabela.pdf --saida saida/ --ia gemini    # ou --ia claude
pdf-intel comparar tabela.pdf --ia gemini                  # as duas leituras em todas as páginas, lado a lado
python benchmarks/evaluate.py --splits real --ia gemini --name gemini_real   # mede contra o gabarito
```

O `pdf-intel` lê o `.env` da pasta em que o comando roda; o que já estiver no ambiente vale mais.
A chave nunca vai para o log nem para o repositório.

> Estado atual: o caminho com IA tem testes com clientes falsos (contrato, recusa, bloqueio, JSON
> inválido, erros transitórios, chave inválida, injeção de instruções). A chamada ao Gemini foi
> conferida até a autenticação da API (formato aceito, chave de teste recusada), mas **nenhuma das
> duas IAs foi medida com uma chave válida**. Os números acima são todos sem IA.
>
> No plano gratuito do Google AI Studio, o Google pode usar o conteúdo enviado para melhorar os
> produtos dele, e pessoas podem revisá-lo. Use só com documentos que podem sair da empresa.

Roteiro para demonstrar ao vivo: [docs/DEMO.md](docs/DEMO.md).

## Configuração

Os padrões ficam em `src/pdf_intelligence/defaults/default.toml` (limites, OCR, validação, IA) e o
vocabulário que o motor reconhece (nomes de coluna, marcas de "sob consulta", títulos de errata etc.)
em `src/pdf_intelligence/defaults/vocabulary.toml`. Para trocar:

```bash
pdf-intel extrair x.pdf --config minha.toml --vocabulario meu_vocab.toml
PDFI_LIMITS__MAX_PAGES=100 pdf-intel extrair x.pdf      # variável de ambiente: PDFI_<SEÇÃO>__<CHAVE>
```

Chaves desconhecidas e valores fora da faixa são recusados na carga (código de saída 2).

## Testes e benchmark

```bash
python benchmarks/generate_dataset.py      # 36 PDFs sintéticos com gabarito (determinístico)
pytest -q                                  # 153 testes: unidade, integração, regressão, segurança
ruff format --check . && ruff check . && mypy
python benchmarks/evaluate.py --name local --comparar benchmarks/reports/final.json
```

O `evaluate.py` mede precisão, recall e F1 por item, acerto por campo, taxa de não identificados,
de incorretos, de erro silencioso, de conferência, recall das armadilhas e tempo, separado por
conjunto, tipo de documento e complexidade. Com `--comparar`, falha se alguma métrica piorar.

## Documentação

| documento | conteúdo |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | camadas, módulos, dependências e como estender |
| [PIPELINE.md](docs/PIPELINE.md) | o que acontece com um PDF, passo a passo |
| [DATA_CONTRACT.md](docs/DATA_CONTRACT.md) | o contrato de saída, campo a campo, e a política de versão |
| [DECISIONS.md](docs/DECISIONS.md) | decisões técnicas e por quê |
| [TESTING.md](docs/TESTING.md) | estratégia de testes, metodologia do benchmark e resultados |
| [SECURITY.md](docs/SECURITY.md) | modelo de ameaça e defesas |
| [DEMO.md](docs/DEMO.md) | roteiro para demonstrar ao vivo, com plano B sem internet |
| [DIAGNOSTICO.md](docs/DIAGNOSTICO.md) | diagnóstico do protótipo que deu origem a este projeto |

## Limitações conhecidas

- Digitalizações de baixa qualidade ainda erram: 92 de 100 e 104 de 108 preços certos nos dois
  documentos do teste. Os erros vão para conferência (erro silencioso zero), mas exigem trabalho humano.
- O vocabulário é em português e inglês. Outro idioma pede um `vocabulary.toml` novo.
- Uma página com duas tabelas que se misturam sem espaço entre elas (sem calha) não é separada.
- Comparação com a tabela do mês anterior (variação de preço suspeita) ainda não existe; o código
  `change_vs_previous` está reservado no contrato.
- O conjunto de teste é majoritariamente sintético, com um único PDF real. Antes de produção, ele
  precisa de uma amostra de tabelas reais de fornecedores com gabarito.

## Licença

MIT.
