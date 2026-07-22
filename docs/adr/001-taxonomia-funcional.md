# ADR 001 — Taxonomia funcional de 14 classes

## Status
Aceita

## Contexto
O detector precisa identificar componentes de arquitetura em diagramas de
provedores distintos (AWS, Azure) para alimentar a análise STRIDE. Datasets
públicos existentes usam taxonomias por serviço (50–185 classes, ex.:
"Athena", "AppFlow"), o que fragmenta os exemplos de treino e não possui
correspondência direta com categorias de ameaça.

## Decisão
Adotar 14 classes funcionais definidas por dois critérios simultâneos:
(1) distinguibilidade visual para um detector de objetos e (2) perfil de
ameaça STRIDE próprio. Serviços equivalentes de provedores diferentes
compartilham a mesma classe (ex.: RDS e Azure SQL → `database`).

Mapeamentos não óbvios, registrados para reprodutibilidade: motores de busca
(Solr, Elasticsearch) → `database`; portais de desenvolvedor → `compute`;
trust boundaries (VPC, subnets, resource groups) não são classes de detecção
— caixas tracejadas de grande área produzem IoU degenerado e a exposição é
inferível pela presença de `internet_gateway`/`user`/`waf_shield`.

## Consequências
Positivas: mais exemplos por classe, generalização entre provedores,
mapeamento 1:1 com a base de ameaças. Negativas: perda de granularidade por
serviço (aceitável — a análise STRIDE opera no nível funcional).
