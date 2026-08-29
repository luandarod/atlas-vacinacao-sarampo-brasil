# Atlas de lacunas vacinais para sarampo no Brasil

**Análise em saúde pública | cobertura vacinal | priorização municipal**

Comecei este projeto por uma pergunta bem concreta:

> O Brasil segue livre da circulação endêmica do sarampo, mas quais municípios podem estar mais vulneráveis por causa de cobertura vacinal abaixo da meta?

Isto não é uma previsão de surto. É uma análise de lacuna de cobertura: organizar dados municipais de vacinação, apontar lugares que merecem revisão e deixar as premissas visíveis, sem esconder tudo atrás de um número bonito demais.

## Por que agora

Em agosto de 2026, o Ministério da Saúde reforçou a vacinação contra sarampo depois de um alerta nas Américas. Naquele momento, o ministério informava 24 casos de sarampo no Brasil em 2026, relacionados à importação do vírus, com 21 ainda em acompanhamento em São Paulo.

O mesmo período coincide com a campanha nacional de multivacinação de 2026, prevista até 1 de setembro de 2026.

Fontes principais:

- [Alerta do Ministério da Saúde sobre sarampo, 13 de agosto de 2026](https://www.gov.br/saude/pt-br/assuntos/noticias-ms/2026/agosto/alerta-sobre-sarampo-nas-americas-reforca-importancia-de-intensificar-vacinacao-no-brasil)
- [Campanha nacional de multivacinação, agosto de 2026](https://www.gov.br/saude/pt-br/assuntos/noticias-ms/2026/agosto/dia-d-mobiliza-criancas-e-adolescentes-para-atualizar-a-caderneta-de-vacinacao)
- [Dados abertos de doses aplicadas pelo PNI em 2026](https://dadosabertos.saude.gov.br/dataset/doses-aplicadas-pelo-programa-de-nacional-de-imunizacoes-pni-2026)
- [Página de transparência em vacinação do Ministério da Saúde](https://www.gov.br/saude/pt-br/acesso-a-informacao/sic/dados-em-transparencia-ativa/svsa/vacinacao)

## Pergunta

Quais municípios eu revisaria primeiro ao procurar vulnerabilidade de cobertura vacinal contra sarampo?

A primeira versão usa uma pontuação simples por município:

- distância em relação à meta de 95% de cobertura;
- sinal de abandono ou esquema incompleto, quando disponível;
- queda recente em relação ao período anterior;
- arquivos de doses aplicadas do PNI em 2026 como contexto de campanha.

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

- `outputs/pontuacao_vulnerabilidade_municipal.csv`
- `outputs/figuras/01_ranking_prioridade_revisao.png`
- `outputs/figuras/02_cobertura_vs_abandono.png`
- `outputs/figuras/03_card_post.png`

## Interpretação

Este é um projeto de triagem de vulnerabilidade de cobertura, não uma previsão de casos e nem um alerta municipal de surto.

Cobertura baixa pode apontar lugares onde o dado, a campanha ou a busca ativa merecem mais atenção. Ainda assim, a pontuação não cobre tudo que uma avaliação epidemiológica precisaria considerar: rotas de importação, investigações locais, redes de contato, mobilidade, sensibilidade da vigilância e registros de caso ficam fora deste primeiro notebook.
