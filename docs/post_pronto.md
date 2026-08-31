# Post pronto

## Texto do post

Tem um erro fácil de cometer ao olhar cobertura vacinal: transformar um número abaixo da meta em um rótulo epidemiológico.

Não dá.

Uma cobertura de 82,9% contra uma meta de 95% não me permite dizer que Salvador está "em risco de surto". A base deste repositório ainda é uma amostra sintética. Ela serve para testar o método, não para fazer um ranking real de municípios.

Mas permite outra pergunta, bem mais útil: por onde a revisão começa?

Foi por isso que tirei a pontuação com pesos escolhidos por conveniência. Ela dava um ar de precisão que o dado não sustentava.

O notebook agora mede a lacuna até a meta e mantém os outros sinais separados: continuidade do esquema, quando há definição comparável, e queda recente, que precisa ser confirmada.

A OMS trata risco de sarampo como algo bem maior do que cobertura. Entram imunidade populacional, desempenho do programa, vigilância e ameaça de exposição. Sem essas partes, chamar uma fila de cobertura de "risco" é errado.

O projeto ficou melhor depois de admitir esse limite.

A régua do card mostra a ideia: 12,1 pontos percentuais abaixo de 95% na maior lacuna da amostra. Não é uma manchete sobre Salvador. É uma pergunta de método.

Link e fontes no primeiro comentário.

## Primeiro comentário

Repositório e metodologia: https://github.com/luandarod/atlas-vacinacao-sarampo-brasil

Referências primárias usadas: meta e vigilância do Ministério da Saúde, ferramenta de avaliação programática de risco de sarampo da OMS e fontes abertas do PNI. Os links estão organizados em `docs/referencias_metodologicas.md`.

#AnáliseDeDados #SaúdePública #Vacinação #DadosAbertos #SUS

## Imagem sugerida

Use a imagem `outputs/figuras/03_card_post.png`.
