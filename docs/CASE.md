# Resposta ao case

O case pede três coisas: como fazer o discovery do processo, o desenho da solução (onde entra a IA e
onde entra a conferência humana) e um protótipo que leia o PDF de exemplo e gere uma planilha com
produto, variação e preço. Este documento responde às três, nessa ordem.

## 1. Discovery

O processo típico: chega uma tabela de preço de fornecedor em PDF, alguém lê, digita ou copia os
preços para o sistema e, às vezes, outra pessoa confere. O discovery serve para saber quanto isso
custa, onde erra e o que uma solução precisa garantir para ser adotada.

O case não traz dados do processo real. Por isso, o que segue é o plano do discovery: quem ouvir,
o que perguntar e o que medir. Os números saem dessas entrevistas e medições, não de suposição.

### Quem entrevistar

| Quem | Por quê | O que perguntar |
|---|---|---|
| Quem digita as tabelas hoje | conhece o trabalho real, os atalhos e as armadilhas | Quanto tempo leva uma tabela? Quais formatos dão mais trabalho? O que você confere duas vezes? Já errou um preço que só foi descoberto depois? |
| Quem confere ou aprova o preço (comprador, pricing) | decide o que é "certo" e o que não pode passar | O que você olha primeiro? Que erro é inaceitável e que erro é tolerável? Quanto tempo a tabela pode esperar? |
| Comercial ou vendas | sente o efeito de um preço errado ou atrasado | Já vendeu com preço desatualizado? O que acontece quando o preço muda e o sistema ainda não sabe? |
| Fornecedores (2 ou 3, de perfis diferentes) | a origem da variedade de formatos | Como a tabela é gerada? Mudaria o formato se pedíssemos? Existe a tabela em planilha ou por API? |
| Dono do sistema que recebe os preços (ERP, cadastro) | define o formato de entrada e as regras de validação | Em que formato o preço entra? Existe código de produto do fornecedor ligado ao nosso? Quem pode alterar um preço? |
| Segurança ou jurídico | tabela de preço pode ser confidencial | O documento pode sair da empresa para uma IA externa? Em que condições? |

### O que medir

Antes de construir, a linha de base do processo atual:

| Métrica | Como medir | Para que serve |
|---|---|---|
| Tabelas por mês e itens por tabela | histórico de e-mails ou da pasta de recebimento | dimensiona o ganho e o custo de IA |
| Tempo por tabela, do recebimento ao preço no sistema | cronometrar 10 tabelas reais com quem digita | é o ganho principal |
| Taxa de erro de digitação | reconferir 10 tabelas já lançadas contra o PDF | define a régua: a solução precisa errar menos que isso |
| Custo de um preço errado | casos reais: venda abaixo do custo, retrabalho, desgaste com o cliente | diz quanto vale a conferência humana |
| Variedade de formatos | separar 30 PDFs reais por tipo: grade, cartões, escaneado, errata, promoção | define o que o motor precisa ler e monta o gabarito de teste |
| Fração escaneada ou com foto | mesma amostra | decide se o OCR é obrigatório |

E depois, com a solução rodando:

| Métrica | Meta |
|---|---|
| Erro silencioso: preço errado marcado como certo | zero. É a métrica que decide a adoção |
| Preço certo sobre o gabarito | acima da taxa de acerto da digitação manual |
| Taxa de conferência: itens mandados para uma pessoa olhar | baixa o bastante para o ganho de tempo existir |
| Tempo total por tabela, conferência incluída | menor que o da digitação |

## 2. Desenho da solução

```mermaid
flowchart LR
    PDF[PDF do fornecedor] --> M[Motor de leitura<br/>layout e OCR]
    M -->|página com dúvida| IA[IA: segunda leitura<br/>Gemini ou Claude]
    IA --> R[Reconciliação<br/>e validação]
    M --> R
    R -->|item com certeza| OK[Planilha: aba Itens<br/>status OK]
    R -->|item com dúvida| H[Conferência humana<br/>aba Conferência, com o motivo]
    H --> OK
    OK --> S[Sistema de preços]
```

**O motor faz a leitura principal, sem IA.** Ele lê a posição das palavras na página, acha as
colunas de preço, o cabeçalho e os blocos, e liga cada preço ao produto e à variação. Nas páginas
escaneadas, usa OCR. É determinístico, roda sem internet e cada valor aponta para o lugar do PDF de
onde saiu.

**A IA entra como segunda opinião, não como fonte.** Por padrão, ela só é chamada nas páginas em
que o motor teve dúvida: nenhum item encontrado, valor sem produto ou OCR com baixa confiança. As
duas leituras são comparadas item a item. Quando concordam, vale a leitura do motor, que aponta o
lugar do preço no PDF. Quando discordam, ou quando só uma das duas acha o item, o
item vai para a conferência humana. A IA nunca decide um preço sozinha. Os motivos estão em
[DECISIONS.md](DECISIONS.md), D8 e D13: custo por página, rastreabilidade do preço e não deixar um
documento malicioso ditar o valor.

**A conferência humana é uma saída do sistema.** O objetivo não é acertar 100% sozinho, e sim
nunca errar em silêncio. Tudo o que tem dúvida vai para a aba Conferência com o motivo, a página e
o texto impresso:

| Motivo | Exemplo |
|---|---|
| Preço fora da faixa da linha | um preço muito acima do das outras variações do mesmo produto |
| Formato ambíguo ou sem centavos | "1.234" pode ser mil e duzentos ou um vírgula dois |
| OCR com baixa confiança | página escaneada com o preço borrado |
| Correção de errata aplicada | o quadro de errata mudou o preço impresso |
| Leituras discordam | o motor e a IA leram valores diferentes |
| Produto herdado da linha anterior | a linha só tem a variação, sem o nome do produto |
| Item que sai de linha | o fornecedor marcou o produto como descontinuado |

Quem confere olha só esses itens, não a tabela inteira. "Sob consulta" e "—" saem como
disponibilidade, nunca como preço zero.

## 3. Protótipo

O motor lê o PDF de exemplo e gera a planilha com produto, variação e preço na aba **Itens**. A
aba **Conferência** traz os itens com dúvida, a aba **Documento** traz fornecedor, vigência e
condições gerais, e o JSON leva o contrato completo.

Resultado no PDF do case (5 páginas: grade, cartões com preço riscado, página escaneada e errata):

- **105 itens** em menos de 2 s, sem IA. São 101 OK e 4 para conferir, cada um com o motivo.
  Os 105 foram comparados item a item com o PDF.
- Com o Gemini relendo as 5 páginas, as **105 leituras batem** com as do motor, em ~75 s.
- No benchmark de 37 documentos com gabarito: preço certo em 99,1% e erro silencioso 0.

Como rodar: [README](../README.md#começar-com-docker). O motor vai empacotado em Docker e roda igual
em Windows, macOS e Linux.

## Próximos passos

O que o discovery decide antes de levar a solução adiante:

1. Montar o gabarito com 30 PDFs reais e medir o motor contra eles, não só contra o PDF do case.
2. Ligar o código de produto do fornecedor ao código interno, para a planilha entrar direto no sistema.
3. Comparar com a tabela anterior do mesmo fornecedor e mandar à conferência as variações grandes
   de preço.
4. Decidir com segurança e jurídico se a IA pode receber os documentos e com qual provedor e contrato.
