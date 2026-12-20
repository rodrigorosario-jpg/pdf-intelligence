# Roteiro de demonstração (5 minutos)

Para mostrar o protótipo ao vivo numa entrevista ou reunião, sem depender da sorte com a internet
ou com a cota gratuita da IA.

Para subir tudo só com o Docker (comandos, validação e recuperação de falhas), veja
[APRESENTACAO.md](APRESENTACAO.md) e o atalho `scripts/demo.sh`.

## Antes (no dia anterior)

```bash
git clone https://github.com/rodrigorosario-jpg/pdf-intelligence && cd pdf-intelligence
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt && pip install --no-deps -e .
cp .env.example .env          # preencha GEMINI_API_KEY (https://aistudio.google.com/apikey)
```

O PDF do case não está no repositório: ele pertence a quem enviou o desafio. Copie a sua cópia e o
gabarito para a pasta `benchmarks/datasets/privado/` (ignorada pelo Git), com os nomes
`real_tabela_exemplo.pdf` e `real_tabela_exemplo.json`.

1. Rode uma vez com IA e **guarde a saída** como plano B:
   ```bash
   mkdir -p demo
   pdf-intel comparar benchmarks/datasets/privado/real_tabela_exemplo.pdf --ia gemini --saida demo/ > demo/comparacao.txt
   ```
2. Meça a IA contra o gabarito (usa cota: são 5 páginas):
   ```bash
   python benchmarks/evaluate.py --splits real --ia gemini --name gemini_real
   ```
   O resultado fica em `benchmarks/reports/gemini_real.md`. Esse número vai para o slide.
3. Deixe abertos: um terminal na pasta do projeto, a planilha `demo/real_tabela_exemplo.xlsx` e o PDF.

## Durante

| tempo | o que mostrar | comando ou tela |
|---|---|---|
| 1 min | o PDF do case: layouts diferentes, uma página escaneada, errata no fim | o PDF aberto |
| 1 min | a extração sem IA, que é a base: segundos, sem custo | `pdf-intel extrair benchmarks/datasets/privado/real_tabela_exemplo.pdf --saida ao_vivo/` |
| 1,5 min | a planilha: aba Itens com produto, variação e preço; aba Conferência com 4 itens, o motivo, a página e o texto impresso | `ao_vivo/real_tabela_exemplo.xlsx` |
| 1 min | a segunda leitura com o Gemini e onde as duas concordam ou divergem | `pdf-intel comparar ... --ia gemini` (ou `cat demo/comparacao.txt`) |
| 0,5 min | os números do benchmark e o CI | `benchmarks/reports/final.md` e a aba Actions do GitHub |

## Se algo der errado

| problema | o que fazer |
|---|---|
| sem internet ou cota esgotada (HTTP 429) | a extração sem IA funciona offline; mostre `demo/comparacao.txt`, gravado de uma execução real |
| chave inválida | o comando para com `Configuração: Chave do Gemini inválida` (código 2); siga sem IA |
| Tesseract não instalado | as páginas nativas saem normalmente; a página 5 (escaneada) fica sem itens, com aviso na planilha |

## Frases para ter prontas

- "A IA não é o motor, é a segunda opinião. Onde as duas leituras concordam, a linha passa direto;
  onde divergem, vai para a pessoa com as duas versões."
- "Medi em 37 PDFs com gabarito. O mais importante não é o 99%: é que nenhum erro saiu marcado como
  certo."
- "Usei o plano gratuito do Gemini porque o PDF é fictício. Com tabela real de fornecedor, eu usaria
  um plano pago ou um contrato que não use os dados para treinar."
- "36 dos 37 PDFs são sintéticos. O primeiro passo do piloto é medir em tabelas reais de vocês."
