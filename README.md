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

## Estrutura do repositório

```text
atlas-vacinacao-sarampo-brasil/
|-- README.md
|-- requirements.txt
|-- data/
|   `-- amostra/
|       `-- amostra_lacuna_vacinal_municipal.csv
|-- docs/
|   |-- fontes_dados.md
|   |-- metodologia.md
|   |-- referencias_metodologicas.md
|   |-- roadmap_calibracao_risco.md
|   |-- post_pronto.md
|   `-- rascunho_post.md
|-- notebooks/
|   `-- atlas_lacunas_vacinais_sarampo.ipynb
|-- outputs/
|   `-- figuras/
`-- src/
    |-- cartao_social.py
    |-- graficos.py
    `-- pontuacao.py
```

## Plano de dados

O notebook roda em dois modos:

1. Modo amostra: usa o pequeno CSV em `data/amostra/` para testar o fluxo.
2. Modo real: troca a amostra por uma exportação municipal de cobertura do DataSUS/TabNet ou dos painéis de vacinação do Ministério da Saúde.

Campos esperados na base real:

```text
uf
municipio
ano
vacina
dose_ou_esquema
cobertura_pct
abandono_pct
meta_cobertura_pct
```

Primeiro recorte que faz sentido:

- Tríplice viral, especialmente primeira e segunda dose quando houver essa separação.
- Comparação opcional com pólio ou outra vacina infantil, para entender se a lacuna parece específica do sarampo ou parte de um problema mais amplo de imunização.

## Saídas

O notebook exporta:

- `outputs/triagem_cobertura_municipal.csv`
- `outputs/figuras/01_ranking_prioridade_revisao.png`
- `outputs/figuras/02_cobertura_vs_abandono.png`
- `outputs/figuras/03_card_post.png`

## Interpretação

Este é um projeto de triagem de cobertura, não uma previsão de casos e nem um alerta municipal de surto.

Cobertura abaixo da meta aponta lugares onde dado, campanha ou busca ativa merecem atenção. Uma avaliação de risco epidemiológico precisaria ainda de vigilância, casos em áreas vizinhas, rotas de importação, mobilidade, grupos vulneráveis e validação contra um desfecho observado. Esses requisitos estão documentados em `docs/roadmap_calibracao_risco.md`.
