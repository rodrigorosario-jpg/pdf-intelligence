# Testes e benchmark

## Testes automatizados (153)

```bash
python benchmarks/generate_dataset.py   # os testes de integração usam o conjunto sintético
pytest -q                               # tudo
pytest -q tests/unit                    # só unidade (~2 s)
pytest -q -m "not slow"                 # sem os de desempenho
```

| pasta | o que cobre |
|---|---|
| `tests/unit` | leitura de preço em vários formatos, datas, texto, tokens e geometria, contrato e configuração, leitores de tabela e lista, interpretação (herança, errata, promoção), regras de validação, leitura com IA (Claude e Gemini) e reconciliação com cliente falso (recusa, bloqueio, corte por tamanho, JSON inválido, erro transitório, chave inválida), opções da linha de comando, arquivo `.env` e relatório de comparação |
| `tests/integration` | layouts sintéticos de desenvolvimento (cada um tem de sair exato), linha de comando, JSON e planilha, lote com arquivo ruim (com e sem isolamento), desempenho |
| `tests/regression` | a amostra real do case: cada item igual ao gabarito, cada armadilha conferida, errata com o impresso em `raw`, metadados, nenhum valor sem dono. A amostra não é versionada; sem ela em `benchmarks/datasets/privado/`, estes testes são pulados |
| `tests/security` | arquivos não confiáveis (não PDF, extensão, vazio, grande, muitas páginas, criptografado, truncado, link simbólico, fora da pasta, bomba de pixels), injeção de instruções, logs sem conteúdo |

Fixtures compartilhadas em `tests/conftest.py` (`make_pdf` gera PDFs com o reportlab dentro do teste;
`needs_tesseract` pula os de OCR se o Tesseract não estiver instalado; `needs_real_sample` pula os que dependem da amostra privada). Casos parecidos usam
`pytest.mark.parametrize`.

Os testes passam em Python 3.11 e 3.13 com as versões de `requirements-lock.txt`.

## Benchmark

```bash
python benchmarks/evaluate.py --name local                      # roda os 37 documentos
python benchmarks/evaluate.py --name local --comparar benchmarks/reports/final.json   # falha se piorar
python benchmarks/evaluate.py --engine baseline --baseline-repo ../repo --name base  # o protótipo
```

### Conjunto

| conjunto | documentos | para quê |
|---|---|---|
| `dev` | 18 (9 layouts × 2 sementes) | desenvolvimento: tabela com grade, sem grade, R$, formato americano, colunas numéricas que não são preço, cartões com pontilhado, página girada, duas colunas de página, digitalizada |
| `holdout` | 10 (5 layouts × 2) | primeira medida cega: imagens, cabeçalho em duas linhas, variação em linhas, página mista, digitalização ruim |
| `holdout2` | 8 (4 layouts × 2) | segunda medida cega, escrita depois das correções do holdout 1 |
| `real` | 1 | a amostra do case, com gabarito feito à mão (105 itens, 5 páginas, uma digitalizada). Não versionada: entra só se estiver em `benchmarks/datasets/privado/` |

O gerador é determinístico: a mesma semente gera o mesmo PDF e o mesmo gabarito.

### Métricas

| métrica | definição |
|---|---|
| precisão, recall, F1 por item | item casado = mesmo produto e mesma variação (texto normalizado) |
| preço certo sobre o gabarito | itens com preço (ou indisponibilidade) igual ao gabarito ÷ itens do gabarito |
| acerto por campo | código, dimensões, disponibilidade, validade, entre os casados |
| taxa de não identificados | itens do gabarito que o motor não achou |
| taxa de incorretos | itens achados com valor errado + itens que não existem no gabarito, sobre os previstos |
| **erro silencioso** | itens errados e marcados `valid` ÷ itens previstos. É o que mais importa |
| taxa de conferência | itens `needs_review` ÷ previstos (o custo humano) |
| recall das armadilhas | armadilhas do gabarito (errata, promoção, valor suspeito, sem centavos, fora de linha) que foram à conferência |
| tempo por documento | segundos, com OCR, sem IA |

### Resultados

Antes (protótipo) e depois, nos 29 documentos que existiam quando o protótipo foi medido:

| | protótipo | esta versão |
|---|---|---|
| documentos que quebram | 26 | 0 |
| F1 | 0,159 | 0,991 |
| recall | 0,086 | 0,991 |
| preço certo sobre o gabarito | 0,086 | 0,989 |
| recall das armadilhas | 0,50 | 1,00 |
| tempo por documento | 0,59 s | 0,89 s |

Versão final nos 37 documentos (`benchmarks/reports/final.md`):

| conjunto | F1 | preço certo | erro silencioso | conferência | armadilhas | s/doc |
|---|---|---|---|---|---|---|
| dev | 1,000 | 1,000 | 0,0 | 0,6% | 100% | 0,29 |
| holdout | 0,979 | 0,972 | 0,0 | 8,3% | 100% | 1,84 |
| holdout2 | 1,000 | 1,000 | 0,0 | 0,0% | — | 0,83 |
| real | 1,000 | 1,000 | 0,0 | 3,8% | 100% | 2,34 |
| **total** | **0,993** | **0,991** | **0,0** | **3,3%** | **100%** | **0,88** |

Por complexidade: baixa 1,000, média 1,000, alta 0,986. O pior tipo é a digitalização de baixa
qualidade (F1 0,942; 92 de 100 e 104 de 108 preços certos), e todos os erros dele foram à conferência.

### Generalização: as duas rodadas cegas

| rodada | quando | F1 | erro silencioso | quebras |
|---|---|---|---|---|
| holdout 1, cego | primeira execução | 0,227 | 0,093 | 0 |
| holdout 2, cego | primeira execução, layouts novos | 0,853 | 0,137 | 0 |
| holdout 2 (protótipo) | — | 0,000 | — | 8 de 8 |

O salto de 0,23 para 0,85 em layouts que o motor nunca viu é a melhor evidência de generalização que
este conjunto permite. Os números de 0,98 a 1,0 dos holdouts na tabela anterior são **depois** de
corrigir o que essas rodadas mostraram e não são medida cega. Ver [DECISIONS.md](DECISIONS.md#d12-metodologia-de-avaliação-honesta).

### Limites desta avaliação

- 36 dos 37 documentos são sintéticos, gerados pelo mesmo código. Um gerador tende a ter vícios que
  o motor aprende sem querer. A medida que falta é um lote de tabelas reais de fornecedores.
- O caminho com IA não entrou no benchmark (sem credencial). Para medir: `python benchmarks/evaluate.py --splits real --ia gemini --name gemini_real` (a IA roda em todas as páginas; o conjunto inteiro pode passar da cota gratuita).
- O tempo foi medido numa máquina de desenvolvimento, com um processo.

## Portões de qualidade (CI)

`.github/workflows/ci.yml`, em cada push e pull request:

1. estrutura do repositório e busca de segredos (`scripts/check_structure.py`);
2. formatação (`ruff format --check`), lint (`ruff check`, complexidade ≤ 10) e tipagem (`mypy --strict`);
3. testes de unidade, integração e regressão, e segurança, em Python 3.11 e 3.13;
4. contrato de dados igual ao schema versionado;
5. `pip-audit --strict` nas dependências travadas;
6. benchmark completo comparado com `benchmarks/reports/final.json`: falha se F1, preço certo,
   armadilhas ou código piorarem mais de 0,005, ou se quebras, erro silencioso ou incorretos subirem;
7. imagem Docker construída em amd64 e em arm64 (a arquitetura dos Macs com chip Apple), extraindo os
   PDFs sintéticos sem rede e sem capacidades, com os preços de uma página nativa e de uma escaneada
   conferidos contra o gabarito; o CI confere
   que ela roda com o uid 10001, que não tem `pip` e que o Trivy não acha vulnerabilidade alta ou
   crítica com correção.

Para bloquear o merge na `main` quando algum passo falhar, ative em *Settings → Branches* uma regra
de proteção exigindo os checks deste workflow.
