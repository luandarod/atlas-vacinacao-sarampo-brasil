# Metodologia

## Escopo

Este projeto ordena municípios para revisão com base em sinais de cobertura vacinal contra sarampo. Não estou tentando prever surtos, e a pontuação não deve ser lida como alerta clínico, epidemiológico ou operacional.

## Unidade de analise

A unidade pretendida é:

```text
municipio x ano x vacina x dose_ou_esquema
```

Para a primeira versão com dados reais, eu começaria pelo período municipal completo mais recente de cobertura da tríplice viral. Se primeira e segunda dose estiverem disponíveis, eu manteria as duas separadas.

## Pontuação

A pontuação inicial é simples de propósito:

```text
lacuna_cobertura = max(0, meta_cobertura_pct - cobertura_pct)
componente_cobertura = 60 * lacuna_cobertura / meta_cobertura_pct
componente_abandono = 25 * max(0, abandono_pct) / 100
componente_queda = 15 se cobertura_caiu_periodo_anterior for verdadeiro

pontuacao_vulnerabilidade = componente_cobertura + componente_abandono + componente_queda
```

Os pesos não são constantes epidemiológicas. São uma regra inicial de priorização: fácil de revisar, fácil de trocar e difícil de confundir com uma caixa-preta.

## Checagens antes de publicar com dados reais

- Confirmar se os percentuais de cobertura estão no nível municipal.
- Confirmar se a cobertura se refere ao municipio de residencia ou de ocorrencia.
- Manter primeira e segunda dose separadas quando as duas existirem.
- Verificar se o período mais recente está completo, parcial ou ligado apenas à campanha.
- Revisar municipios com valores impossiveis, como cobertura acima de 150% ou abandono negativo.
- Registrar a data oficial de extração dos dados.

## Limites

Lacuna de cobertura não é a mesma coisa que risco de surto. Uma avaliação completa precisaria de exposição à importação do vírus, investigações de caso, estimativa de população suscetível, mobilidade local, calendário de campanha e sensibilidade da vigilância.
