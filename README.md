# Atlas de lacunas vacinais para sarampo no Brasil

**Análise em saúde pública | cobertura vacinal | priorização municipal**

Comecei este projeto por uma pergunta bem concreta:

> O Brasil segue livre da circulação endêmica do sarampo, mas quais municípios têm cobertura registrada abaixo da meta e merecem revisão primeiro?

Isto não é uma previsão de surto nem um escore de risco. É uma triagem de lacuna de cobertura: organizar dados municipais de vacinação, apontar lugares que merecem revisão e deixar as premissas visíveis, sem esconder tudo atrás de um número bonito demais.

## Por que agora

Em agosto de 2026, o Ministério da Saúde reforçou a vacinação contra sarampo depois de um alerta nas Américas. Naquele momento, o ministério informava 24 casos de sarampo no Brasil em 2026, relacionados à importação do vírus, com 21 ainda em acompanhamento em São Paulo.

O mesmo período coincide com a campanha nacional de multivacinação de 2026, prevista até 1 de setembro de 2026.

Fontes principais:

- [Alerta do Ministério da Saúde sobre sarampo, 13 de agosto de 2026](https://www.gov.br/saude/pt-br/assuntos/noticias-ms/2026/agosto/alerta-sobre-sarampo-nas-americas-reforca-importancia-de-intensificar-vacinacao-no-brasil)
- [Campanha nacional de multivacinação, agosto de 2026](https://www.gov.br/saude/pt-br/assuntos/noticias-ms/2026/agosto/dia-d-mobiliza-criancas-e-adolescentes-para-atualizar-a-caderneta-de-vacinacao)
- [Dados abertos de doses aplicadas pelo PNI em 2026](https://dadosabertos.saude.gov.br/dataset/doses-aplicadas-pelo-programa-de-nacional-de-imunizacoes-pni-2026)
- [Página de transparência em vacinação do Ministério da Saúde](https://www.gov.br/saude/pt-br/acesso-a-informacao/sic/dados-em-transparencia-ativa/svsa/vacinacao)

## Pergunta

Quais municípios eu revisaria primeiro ao procurar cobertura vacinal contra sarampo abaixo da meta do PNI?

A primeira versão separa, sem somar pesos:

- distância em relação à meta de 95% de cobertura do PNI;
- continuidade do esquema, quando o campo de abandono estiver documentado e for comparável;
- queda recente, como sinal a confirmar;
- arquivos de doses aplicadas do PNI em 2026 como contexto de campanha.

A fila é lexicográfica: maior lacuna até a meta, depois continuidade do esquema e queda recente. Ela não estima risco de surto. A base metodológica e o plano para uma versão empírica estão em `docs/metodologia.md` e `docs/referencias_metodologicas.md`.

## O que os dados mostram

Execução de 2026-12-24, sobre 5,570 municípios e o período 2015-2022:

| | 2015 | 2022 |
|---|---|---|
| Mediana municipal, primeira dose | 97.93% | 91.66% |
| Mediana municipal, segunda dose | 80.82% | 67.22% |
| Municípios abaixo da meta, primeira dose | 2,295 | 3,084 |
| Municípios abaixo da meta, segunda dose | 3,790 | 4,689 |

A primeira dose caiu e se recuperou em parte. A segunda, que é a que fecha a suscetibilidade ao sarampo, não se recuperou: 4,689 municípios abaixo da meta em 2022, de 5,503 com registro. Só 138 municípios no país inteiro nunca ficaram abaixo da meta na primeira dose em todos os anos da série.

1,548 municípios carregam ao menos um registro implausível (cobertura zerada, acima de 150% ou ano sem registro). Eles entram na fila sinalizados, nunca descartados em silêncio: tratar falha de registro como lacuna de cobertura produz a lista de prioridade errada.

Painel público: <https://luandarodrigues-portfolio.vercel.app/dashboards/atlas-vacinacao-sarampo-brasil/>

## Por que a série termina em 2022

É o último ano da base de cobertura do TabNet. De 2023 em diante a cobertura passou a ser calculada por indivíduo, nos painéis baseados na RNDS, com outra metodologia. Emendar as duas séries criaria uma tendência artificial, então o atlas fica com a série comparável e diz isso em voz alta.

Isso muda a pergunta para melhor. Para um alerta de sarampo hoje, o que importa não é a cobertura de um ano, é onde a falha de imunização se acumulou: uma criança não vacinada em 2019 continua suscetível agora.

## Como os dados se atualizam

Não há download manual no caminho. O GitHub Actions roda a extração todo dia 3, e dá para forçar pelo botão "Run workflow":

```text
scripts/extrair_tabnet.py      le o formulario do TabNet, monta a consulta,
                               baixa o CSV gerado para data/bruto/
scripts/construir_triagem.py   aplica as regras de triagem e escreve outputs/
.github/workflows/             agenda mensal, confere a saida e publica
```

O extrator lê o formulário do TabNet a cada execução em vez de ter os parâmetros fixos no código, então um ano novo publicado pelo DATASUS entra sozinho. Se o formulário mudar a ponto de quebrar a consulta, o job falha de forma visível em vez de publicar dado errado, e há uma checagem de sanidade antes de qualquer commit.

Para rodar na mão:

```bash
python scripts/extrair_tabnet.py
python scripts/construir_triagem.py
```

## Saídas

- `outputs/triagem_cobertura_municipal.csv` — a fila completa, um município por linha
- `outputs/resumo_nacional.json` — séries nacionais, agregados por UF e contagens
- `data/bruto/cobertura_triplice_viral_d1.csv` e `_d2.csv` — o que o TabNet devolveu, sem tratamento

A fila é lexicográfica, sem somar pesos: déficit acumulado até a meta, depois a lacuna do último ano, depois a desistência entre a primeira e a segunda dose.

## Interpretação

Este é um projeto de triagem de cobertura, não uma previsão de casos e nem um alerta municipal de surto.

Cobertura abaixo da meta aponta lugares onde dado, campanha ou busca ativa merecem atenção. Uma avaliação de risco epidemiológico precisaria ainda de vigilância, casos em áreas vizinhas, rotas de importação, mobilidade, grupos vulneráveis e validação contra um desfecho observado. Esses requisitos estão documentados em `docs/roadmap_calibracao_risco.md`.
