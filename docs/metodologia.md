# Metodologia

## O que este projeto mede hoje

Esta versao e uma triagem de cobertura vacinal. Ela identifica municipios cuja cobertura registrada para a dose ou esquema analisado esta abaixo da meta de 95% do PNI e organiza a revisao do dado.

Ela nao estima probabilidade de surto, nao classifica risco epidemiologico e nao substitui a vigilancia local.

## Base normativa e bibliografica

- O PNI estabelece meta de 95% de cobertura para a triplice viral, com homogeneidade municipal. A Nota Tecnica Conjunta n. 124/2025 tambem destaca a necessidade de atingir a meta na segunda dose.
- A ferramenta de avaliacao programatica de risco de sarampo da OMS usa quatro dimensoes: imunidade populacional, desempenho do programa, qualidade da vigilancia e ameaca de exposicao. Cobertura de MCV1/MCV2 e abandono entre doses sao apenas parte do conjunto.
- A classificacao de risco da OMS usa uma pontuacao definida por consenso tecnico. Este projeto nao reproduz esse escore porque ainda nao contem todas as dimensoes e porque seria inadequado recalibrar pesos sem desfecho epidemiologico.

As referencias e os links oficiais estao em `docs/referencias_metodologicas.md`.

## Unidade de analise

```text
municipio x ano x vacina x dose_ou_esquema
```

A analise real deve manter MCV1 e MCV2 separadas. O percentual de abandono so deve entrar quando tiver definicao, numerador e denominador comparaveis entre as duas doses.

## Regra de triagem

Para cada linha:

```text
lacuna_meta_pct = max(0, meta_cobertura_pct - cobertura_pct)
```

O resultado principal e binario e observavel:

```text
cobertura_abaixo_meta = cobertura_pct < 95
```

Sao exibidos separadamente, sem soma de pesos:

- lacuna em pontos percentuais ate a meta;
- continuidade do esquema, quando o campo tiver dicionario e comparabilidade documentados;
- queda recente, como sinal a confirmar.

A fila e ordenada de forma lexicografica: maior lacuna ate a meta, depois maior sinal documentado de continuidade incompleta e, por ultimo, queda recente. Esta ordem organiza revisao. Ela nao e um escore de risco.

## Checagens antes de usar dados reais

- Confirmar que a cobertura esta no nivel municipal e informar se e por residencia ou ocorrencia.
- Separar D1 e D2 da triplice viral.
- Registrar data, versao, denominador e fonte da extracao.
- Verificar cobertura acima de 150%, percentual negativo e periodos incompletos antes de interpretar.
- Calcular abandono somente a partir de doses e coortes comparaveis.
- Tratar quedas recentes como hipotese de revisao, nao como evidencia de perda de protecao sem avaliar atraso de registro e denominador.

## O que falta para uma conclusao de risco

Uma analise de risco de sarampo precisaria, no minimo, das dimensoes de vigilancia e ameaca de exposicao que estao fora desta versao: investigacao e notificacao de casos, qualidade da vigilancia, casos em areas vizinhas, mobilidade, densidade e grupos vulneraveis.

O plano para uma versao empirica, com desfecho, validacao temporal e calibracao, esta em `docs/roadmap_calibracao_risco.md`.
