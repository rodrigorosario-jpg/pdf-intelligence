# pdf-intelligence

Extrai tabelas de preço de fornecedores a partir de PDFs **sem layout fixo** e entrega uma saída
padronizada (JSON versionado + planilha), em que cada valor diz de onde veio, com que confiança e
se precisa de conferência humana.

O motor não conhece nenhum fornecedor. Ele lê a geometria da página (posições das palavras), descobre
quais colunas têm cara de preço, acha o cabeçalho, separa blocos e colunas de página, e só depois
interpreta o conteúdo. O que não tem certeza vai para conferência; o que não encontra fica marcado
como não encontrado. **Ele nunca inventa valor para preencher um campo.**

## Por onde começar

1. **[docs/CASE.md](docs/CASE.md)**: a resposta ao case, em 5 minutos de leitura. Discovery, desenho
   da solução (onde entra a IA e onde entra a conferência humana) e protótipo.
2. **[Resultado no PDF do case](#resultado-no-pdf-do-case)**: o que o protótipo extraiu do PDF de exemplo.
3. **[Começar com Docker](#começar-com-docker)**: rodar na sua máquina em 5 passos, em Windows,
   macOS ou Linux.
4. **[Documentação](#documentação)**: os detalhes técnicos, para quem quiser ir mais fundo.

## Resultado no PDF do case

O PDF de exemplo do case tem 5 páginas com layouts diferentes: tabela em grade, cartões com preço
riscado, página escaneada e quadro de errata. Sem IA, o motor leva menos de 2 s:

- **105 itens**, 101 OK e 4 para conferir, cada um com o motivo. JAT-02 tem um preço fora da faixa
  da linha, que não é corrigido por conta própria. CAM-01 recebeu a correção da errata, aplicada só
  ao couro. QUA-45 está sem centavos e sai de linha. JUC-01 teve OCR com baixa confiança.
- "sob consulta" e "—" saem como disponibilidade, não como preço. A promoção da ALE-65 sai em duas
  linhas, com a validade de cada uma.
- Fornecedor, número da tabela, vigência e as 7 condições gerais vão para a aba Documento.
- Com o Gemini lendo as 5 páginas (`comparar`), as **105 leituras batem** com as do motor, em
  ~75 s.

A planilha entregue tem, na aba **Itens**, código, produto, variação, preço, disponibilidade,
validade e status. Página, texto impresso e evidência ficam na aba **Conferência** e no JSON.

## Começar com Docker

O caminho mais simples, e o mesmo em **Windows, macOS e Linux**.

**Por que empacotado.** O motor vai pronto numa imagem Docker, com tudo de que precisa para ler um
PDF: o Python, as bibliotecas nas versões travadas por hash (`requirements-runtime.txt`), o
Tesseract com o idioma português e uma base fixada por digest. Nada é instalado na máquina de quem
usa, e o resultado não depende do que já existe nela. O mesmo PDF dá a mesma planilha num notebook
Windows, num Mac ou num servidor Linux, e o que foi medido aqui é o que roda lá. O CI constrói e
testa a imagem para processadores Intel/AMD e ARM (Apple Silicon).

Só o Docker é necessário. Os comandos `docker compose` são idênticos nos três sistemas; muda só o
jeito de copiar e abrir arquivos, indicado abaixo.

1. **Instale e abra o Docker.** No Windows e no Mac, instale o
   [Docker Desktop](https://www.docker.com/products/docker-desktop/) (no Windows, ele usa o WSL 2,
   que o instalador configura). Abra o app e espere ele terminar de iniciar. No Linux, basta o
   Docker Engine com o plugin Compose. O Docker está pronto quando `docker ps` responde sem erro.
2. **Entre na pasta do projeto**, no terminal (PowerShell no Windows, Terminal no Mac e no Linux).
   Todos os comandos rodam dela. Fora dela, o Docker responde `no configuration file provided`.
   Sem Git, baixe o ZIP pelo botão **Code > Download ZIP** do GitHub e descompacte.
   ```bash
   git clone https://github.com/rodrigorosario-jpg/pdf-intelligence
   cd pdf-intelligence
   docker compose build                  # só na primeira vez, alguns minutos
   ```
3. **Coloque o PDF em `entrada/`.** É a única pasta que o contêiner enxerga.
   ```powershell
   # Windows (PowerShell)
   mkdir entrada, saida
   copy $HOME\Downloads\tabela.pdf entrada\
   ```
   ```bash
   # macOS e Linux
   mkdir -p entrada saida
   cp ~/Downloads/tabela.pdf entrada/
   ```
4. **Extraia.** Dentro do contêiner, a pasta `entrada/` aparece como `/dados/entrada/` e a pasta
   `saida/` como `/dados/saida/`. Esses caminhos usam `/` também no Windows, porque são do contêiner.
   ```bash
   docker compose run --rm extrator extrair /dados/entrada/tabela.pdf --saida /dados/saida
   # com o PDF do case: 105 itens, 101 OK, 4 para conferir, 0 valores sem item
   ```
5. **Abra a planilha** `saida/tabela.xlsx`: `start saida\tabela.xlsx` no Windows,
   `open saida/tabela.xlsx` no Mac ou pelo gerenciador de arquivos. O JSON com o contrato completo
   fica ao lado.

Para uma pasta inteira, um processo isolado por PDF:

```bash
docker compose run --rm extrator lote /dados/entrada --saida /dados/saida --isolar
```

**Com IA (opcional).** Crie o `.env` com a chave (`copy .env.example .env` no Windows,
`cp .env.example .env` no Mac e no Linux, e preencha `GEMINI_API_KEY`) e use o serviço `extrator-ia`:

```bash
docker compose run --rm extrator-ia extrair  /dados/entrada/tabela.pdf --ia gemini --saida /dados/saida
docker compose run --rm extrator-ia comparar /dados/entrada/tabela.pdf --ia gemini --saida /dados/saida/comparacao
```

O `extrair` chama a IA só nas páginas com dúvida. O `comparar` faz as duas leituras em todas as
páginas e mostra, por página, quantos itens batem. Se todas as páginas falharem com
`Sem resposta do Gemini: ConnectError`, a máquina está sem conexão com o Google (Wi-Fi, VPN, saída do
repouso). A leitura sem IA sai completa mesmo assim; confira a rede e rode de novo.

O serviço `extrator` roda sem rede, com sistema de arquivos só de leitura, sem privilégios e com
limite de memória (veja `docker-compose.yml`). O `extrator-ia` é o único que tem rede e recebe o `.env`.

## Começar sem Docker

Requisitos: Python 3.11 ou mais novo e o Tesseract com o idioma português. O CI testa esse caminho
no Linux; no Windows, prefira o Docker.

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
python benchmarks/generate_dataset.py          # gera os PDFs sintéticos de teste
pdf-intel extrair benchmarks/datasets/generated/dev_cards_1.pdf --saida saida/
# dev_cards_1.pdf: 21 itens, 21 OK, 0 para conferir, 0 valores sem item
```

Gera `saida/dev_cards_1.json` (contrato completo) e `saida/dev_cards_1.xlsx` com as
abas **Itens** (produto, variação e preço), **Conferência**, **Pendências** e **Documento**.

O PDF de exemplo do case não faz parte do repositório, porque pertence a quem enviou o desafio.
Quem tiver uma cópia pode colocá-la em `benchmarks/datasets/privado/` (pasta ignorada pelo Git);
os testes e o benchmark da amostra real passam a rodar.

Processar uma pasta, um processo isolado por PDF, com limite de tempo e memória:

```bash
pdf-intel lote pasta_de_pdfs/ --saida saida/ --isolar --processos 4
```

Um PDF inválido não derruba o lote: ele vai para `saida/falhas.json` e os outros seguem.

Códigos de saída: `0` ok, `1` algum documento falhou, `2` configuração inválida, `3` documento lido
sem nenhum item (não é tratado como sucesso).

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
> inválido, erros transitórios, conexão derrubada, chave inválida, injeção de instruções). O Gemini
> foi calibrado com chave válida no PDF do case: raciocínio `low` (`llm.gemini_thinking`) e uma
> regra no prompt para preço riscado e errata. Com isso, as 105 leituras batem com as do layout em
> ~75 s, contra 5 a 15 min antes ([D13](docs/DECISIONS.md)). Nenhuma IA foi medida contra o
> gabarito do benchmark: os números acima são todos sem IA.
>
> No plano gratuito do Google AI Studio, o Google pode usar o conteúdo enviado para melhorar os
> produtos dele, e pessoas podem revisá-lo. Use só com documentos que podem sair da empresa.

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

O motor foi medido em 37 PDFs com gabarito, 36 sintéticos e o do case, e comparado com o protótipo
que veio antes deste repositório:

| | protótipo inicial | esta versão |
|---|---|---|
| documentos que quebram (29 do benchmark) | 26 | 0 |
| F1 por item (29 documentos) | 0,159 | 0,991 |
| preço certo sobre o gabarito (37 documentos) | — | 0,991 |
| erro silencioso (errado e marcado como OK) | — | 0,0 |
| armadilhas mandadas à conferência | 50% | 100% |
| tempo médio por documento | 0,59 s | 0,88 s |

Os números vêm de `benchmarks/reports/` e são reproduzíveis com os comandos abaixo.
A leitura em layouts nunca vistos foi medida em duas rodadas cegas; os detalhes, inclusive o que
falhou, estão em [docs/TESTING.md](docs/TESTING.md).

```bash
python benchmarks/generate_dataset.py      # 36 PDFs sintéticos com gabarito (determinístico)
pytest -q                                  # 155 testes: unidade, integração, regressão, segurança
ruff format --check . && ruff check . && mypy
python benchmarks/evaluate.py --name local --comparar benchmarks/reports/final.json
```

O `evaluate.py` mede precisão, recall e F1 por item, acerto por campo, taxa de não identificados,
de incorretos, de erro silencioso, de conferência, recall das armadilhas e tempo, separado por
conjunto, tipo de documento e complexidade. Com `--comparar`, falha se alguma métrica piorar.

## Documentação

| documento | conteúdo |
|---|---|
| [CASE.md](docs/CASE.md) | resposta ao case: discovery, desenho da solução e protótipo |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | camadas, módulos, dependências e como estender |
| [PIPELINE.md](docs/PIPELINE.md) | o que acontece com um PDF, passo a passo |
| [DATA_CONTRACT.md](docs/DATA_CONTRACT.md) | o contrato de saída, campo a campo, e a política de versão |
| [DECISIONS.md](docs/DECISIONS.md) | decisões técnicas e por quê |
| [TESTING.md](docs/TESTING.md) | estratégia de testes, metodologia do benchmark e resultados |
| [SECURITY.md](docs/SECURITY.md) | modelo de ameaça e defesas |

## Limitações conhecidas

- Digitalizações de baixa qualidade ainda erram: 92 de 100 e 104 de 108 preços certos nos dois
  documentos do teste. Os erros vão para conferência (erro silencioso zero), mas exigem trabalho humano.
- O vocabulário é em português e inglês. Outro idioma pede um `vocabulary.toml` novo.
- Uma página com duas tabelas que se misturam sem espaço entre elas (sem calha) não é separada.
- Comparação com a tabela do mês anterior (variação de preço suspeita) ainda não existe; o código
  `change_vs_previous` está reservado no contrato.
- O conjunto de teste é majoritariamente sintético, com um único PDF real. Antes de produção, ele
  precisa de uma amostra de tabelas reais de fornecedores com gabarito.

## Licença e condições de uso

Copyright (c) 2026 Rodrigo Rosario. Código fonte disponível para leitura e avaliação, **não é
software livre**. Distribuído sob a [PolyForm Strict License 1.0.0](LICENSE), com a permissão
adicional de [AVALIACAO.md](AVALIACAO.md). Titularidade e itens de terceiros em [NOTICE](NOTICE).

| uso | permitido? |
|---|---|
| ler, baixar e executar para avaliar o autor num processo seletivo | sim, durante o processo ([AVALIACAO.md](AVALIACAO.md)) |
| estudo pessoal, pesquisa e outros usos não comerciais | sim, sem modificar nem distribuir (licença) |
| usar em produção ou em atividade comercial, inclusive com documentos reais | não, sem autorização por escrito |
| copiar, adaptar ou reescrever o código, o pipeline ou os testes num produto ou ferramenta interna | não, sem autorização por escrito |
| distribuir, publicar ou sublicenciar | não |
| treinar ou ajustar modelos de IA com o conteúdo | não, sem autorização por escrito |

Para pedir autorização, fale com o autor pelo perfil [github.com/rodrigorosario-jpg](https://github.com/rodrigorosario-jpg).

O que esta licença não faz:

- Não protege ideias, métodos nem conceitos gerais, só o código e os textos como obras (Lei 9.610/98,
  art. 8º). Uma reimplementação independente da mesma ideia não é coberta.
- Não impede, por si só, um uso indevido: ela dá base para exigir que pare, mas fazer valer depende
  de provas e, se for o caso, de medida judicial.
- Não alcança cópias das versões 0.1.0 e 0.2.0, publicadas sob a licença MIT antes desta mudança.
  Para quem as obteve naquela época, a MIT continua valendo para aquelas versões.

O resumo acima não substitui os textos: em caso de diferença, vale o texto oficial em inglês da
licença, acrescido da permissão de [AVALIACAO.md](AVALIACAO.md). Este resumo não é parecer jurídico.
