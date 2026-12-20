# Guia de execução para a apresentação ao vivo

Como subir o pdf-intelligence só com o Docker e apresentá-lo sem surpresas. O roteiro do que mostrar
está em [DEMO.md](DEMO.md); aqui ficam os comandos, a validação e a recuperação de falhas.

Tudo foi executado em 20/12/2026 num Mac com Apple Silicon (Docker Desktop 29.10.2), com o PDF do
case e uma chave real do Gemini. O caminho principal **não depende de internet**: a extração sem IA
roda num contêiner sem rede. A IA é opcional e tem plano B gravado.

## 1. Dependências

| O quê | Obrigatório? | Para quê |
|---|---|---|
| Docker Desktop ativo (ou Docker Engine + Compose v2) | sim | roda tudo; não há servidor, porta nem banco: é uma CLI em lote |
| Imagem `pdf-intelligence:local` | sim | motor, dependências travadas e Tesseract (`por`) |
| PDF em `entrada/` | sim | o PDF do case não está no repositório; o contêiner só enxerga `entrada/` |
| Internet | só no build e na IA | `docker compose build` e chamadas ao Gemini |
| `.env` com `GEMINI_API_KEY` | só na IA | sem `.env`, o serviço `extrator-ia` não sobe; o `extrator` (sem rede) não usa o arquivo |

## 2. Configuração

`.env` na raiz, a partir do [.env.example](../.env.example) (ignorado pelo Git):

| Variável | Uso |
|---|---|
| `GEMINI_API_KEY` | `--ia gemini`. Chave em https://aistudio.google.com/apikey. No plano gratuito o Google pode usar o conteúdo enviado: só documentos que podem sair da empresa |
| `PDFI_LLM__GEMINI_THINKING` | `low` (padrão), `medium` ou `high`, em minúsculas. Medição em [DECISIONS.md](DECISIONS.md) (D13) |
| `PDFI_LLM__GEMINI_MODEL` | troca o modelo (padrão `gemini-3.8-flash`); o modelo precisa aceitar `thinking_level` |
| `PDFI_<SEÇÃO>__<CHAVE>` | qualquer chave de [default.toml](../src/pdf_intelligence/defaults/default.toml) |

Valor inválido encerra com código 2. Os padrões são os testados: nada precisa mudar para a demonstração.

## 3. Comandos

### Véspera, com internet

```bash
git clone https://github.com/rodrigorosario-jpg/pdf-intelligence && cd pdf-intelligence
cp .env.example .env            # preencha GEMINI_API_KEY=
mkdir -p entrada && cp ~/Downloads/Case_IA_Tabela_de_Precos_Exemplo.pdf entrada/
scripts/demo.sh preparar        # imagem, plano B e imagem exportada (~10 min, quase tudo no build e na exportação)
scripts/demo.sh verificar       # tem que terminar em "Pronto para apresentar."
```

`preparar` grava em `saida/plano_b/`: a extração offline de referência, a comparação layout x Gemini
das 5 páginas (`comparacao.txt`, ~75 s) e a imagem exportada (`imagem-pdf-intelligence.tar.gz`).
Se alguma página da IA falhar, o plano B não é gravado: rode `preparar` de novo.

### Na hora

```bash
scripts/demo.sh verificar       # 15 s, sem rede
scripts/demo.sh offline         # o principal: saida/ao_vivo/*.xlsx, em segundos
scripts/demo.sh ia              # opcional: Gemini só nas págs. com dúvida (1 e 5), ~10 s
scripts/demo.sh plano-b         # se não houver rede ou a IA falhar
```

Sem o script, os mesmos comandos (no macOS, talvez seja preciso
`export PATH=/Applications/Docker.app/Contents/Resources/bin:$PATH`):

```bash
docker compose run --rm extrator extrair /dados/entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf --saida /dados/saida/ao_vivo
docker compose run --rm extrator-ia extrair /dados/entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf --ia gemini --saida /dados/saida/ao_vivo_ia
docker compose run --rm extrator-ia comparar /dados/entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf --ia gemini --saida /dados/saida/comparacao
```

## 4. Validação

`scripts/demo.sh verificar` confere Docker, memória, imagem, PDF, chave (sem exibir o valor) e plano
B, e roda uma extração offline. Resultado esperado no PDF do case:

| Verificação | Esperado |
|---|---|
| Linha final do `offline` | `105 itens, 101 OK, 4 para conferir, 0 valores sem item` |
| Código de saída | `0` (`1` documento falhou, `2` configuração inválida, `3` nenhum item) |
| Documento | Oficina Modelo Móveis, tabela nº 27, vigência 04/01/2027, 7 condições, 4 notas |
| Para conferir | JAT-02 (preço destoa), CAM-01 (errata aplicada), QUA-45 (sem centavos, sai de linha), JUC-01 (OCR baixo) |
| Planilha, aba Itens | Código, Produto, Variação, Preço (R$), Disponibilidade, Válido de, Válido até, Status |
| Comparação com o Gemini | 105 concordam, 0 divergem, em ~75 s |

Número diferente significa motor, vocabulário ou PDF alterado: não apresente sem entender por quê.

## 5. Limitações conhecidas

- **No modo padrão (`fallback`), a IA só lê páginas sem itens ou com dúvida.** No case, isso são as
  págs. 1 e 5. Para ver as duas leituras em todas as páginas, use `comparar`.
- **O JUC-01 Couro continua "para conferir" mesmo quando o Gemini lê o mesmo valor.** É
  conservador de propósito: o alerta do OCR não some só porque a IA concordou.
- **O Gemini gratuito oscila.** Em 20/12/2026 houve HTTP 503/504 e conexões derrubadas. Os códigos
  HTTP e as conexões caídas são repetidos até 3 vezes; se ainda falhar, a página sai só com a
  leitura local, marcada `falhou`.
- **A imagem não traz `pytest` nem `reportlab`** (só o necessário para extrair). Os testes rodam no
  CI ou fora do Docker ([README](../README.md#testes-e-benchmark)).
- **Linux:** o contêiner roda como UID 10001; `saida/` precisa ser gravável por ele
  (`sudo chown 10001 saida`). Não acontece no macOS; não testado aqui.

Limitações do motor: [README](../README.md#limitações-conhecidas).

## 6. Falhas e recuperação

| Sintoma | O que fazer |
|---|---|
| `docker: command not found` | use `scripts/demo.sh`, que acha o CLI do Docker Desktop sozinho |
| `Cannot connect to the Docker daemon` | abra o Docker Desktop, espere ~30 s, rode `verificar` |
| imagem ausente | com internet: `docker compose build`; sem: `scripts/demo.sh carregar-imagem` |
| build falha baixando pacotes | `scripts/demo.sh carregar-imagem`, com o `.tar.gz` da véspera |
| `env file .../.env not found` | `cp .env.example .env` e preencha, ou siga só com `offline` |
| `Chave do Gemini inválida` (código 2) | gere outra no AI Studio; ao vivo, `plano-b` |
| `HTTP 400` logo na primeira chamada | modelo sem `thinking_level`: volte `PDFI_LLM__GEMINI_MODEL` ao padrão |
| `falhou`, `HTTP 503/504` ou `HTTP 429` | Google instável ou cota esgotada: o resto do documento já saiu; `plano-b` |
| IA parada há mais de 1 min | `Ctrl+C` e `plano-b` |
| `o PDF precisa estar em entrada/` | `cp <arquivo>.pdf entrada/` |
| `exit 137` sem mensagem | falta de memória: feche apps ou aumente a memória em Docker Desktop > Settings > Resources |
| código 3, "nenhum item" | confira se é o PDF certo |

Último recurso, sem Docker: a planilha e o `comparacao.txt` em `saida/plano_b/`, gravados de uma
execução real.
