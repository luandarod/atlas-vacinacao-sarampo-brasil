# Fontes de dados

## Contexto oficial

- Alerta do Ministério da Saúde sobre sarampo, 13 de agosto de 2026: https://www.gov.br/saude/pt-br/assuntos/noticias-ms/2026/agosto/alerta-sobre-sarampo-nas-americas-reforca-importancia-de-intensificar-vacinacao-no-brasil
- Campanha nacional de multivacinação, agosto de 2026: https://www.gov.br/saude/pt-br/assuntos/noticias-ms/2026/agosto/dia-d-mobiliza-criancas-e-adolescentes-para-atualizar-a-caderneta-de-vacinacao
- Página de transparência em vacinação: https://www.gov.br/saude/pt-br/acesso-a-informacao/sic/dados-em-transparencia-ativa/svsa/vacinacao

## Dados abertos

A base de doses aplicadas pelo PNI em 2026 está disponível no OpenDataSUS e tem atualização semanal. A página informa que os arquivos são separados por mês de vacinação e incluem 60 variáveis em CSV.

Página da base:

https://dadosabertos.saude.gov.br/dataset/doses-aplicadas-pelo-programa-de-nacional-de-imunizacoes-pni-2026

Arquivos CSV ZIP listados na pagina:

- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_jan_2026_csv.zip
- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_fev_2026_csv.zip
- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_mar_2026_csv.zip
- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_abr_2026_csv.zip
- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_mai_2026_csv.zip
- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_jun_2026_csv.zip
- https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/PNI/csv/vacinacao_jul_2026_csv.zip

## Nota de implementacao

Para um atlas de lacunas de cobertura, percentuais municipais do DataSUS/TabNet ou dos painéis de cobertura do Ministério da Saúde são melhores do que registros brutos de doses aplicadas. As doses mostram atividade. Sozinhas, elas não entregam automaticamente o denominador da população elegível.

Minha preferencia:

- usar exportações municipais de cobertura como camada com denominador;
- usar os arquivos de doses aplicadas do PNI como sinal de atividade da campanha em 2026.
