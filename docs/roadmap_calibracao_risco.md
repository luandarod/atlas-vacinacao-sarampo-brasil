# Roadmap para uma analise empirica de risco

## Pergunta futura

Qual a associacao entre sinais de imunidade populacional, qualidade da vigilancia e ameaca de exposicao em um periodo anterior e a ocorrencia posterior de caso confirmado ou transmissao secundaria de sarampo?

Essa pergunta e diferente da triagem atual e exige um desfecho observado.

## Painel minimo

- municipio e periodo de referencia;
- MCV1 e MCV2, com denominadores e data de extracao;
- abandono calculado entre doses comparaveis;
- notificacoes, investigacao oportuna e classificacao final de casos;
- casos confirmados em municipios vizinhos e importacao documentada;
- variaveis de exposicao justificadas, como densidade ou fluxos de mobilidade, quando disponiveis;
- registro de campanhas e mudancas de calendario.

## Modelo e validacao

1. Definir o desfecho antes de escolher variaveis: caso confirmado, transmissao secundaria ou surto, sempre em periodo posterior aos preditores.
2. Usar separacao temporal entre treino e teste para evitar vazamento de informacao.
3. Ajustar modelo de contagem ou probabilidade compativel com eventos raros e excesso de zeros, com efeitos por UF quando necessario.
4. Relatar calibracao, discriminacao, incerteza e desempenho por periodo e regiao.
5. Comparar contra baselines simples: cobertura D2 isolada e regra de cobertura abaixo de 95%.
6. Fazer revisao epidemiologica antes de publicar qualquer mapa municipal.

## Regra de publicacao

Enquanto esse painel e essa validacao nao existirem, o projeto so deve concluir sobre cobertura registrada e necessidade de revisao. Ele nao deve usar as palavras "risco de surto", "probabilidade" ou "previsao" para os municipios.
