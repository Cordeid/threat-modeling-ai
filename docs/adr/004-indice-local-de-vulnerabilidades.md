# ADR 004 — Índice local de vulnerabilidades (SQLite FTS5)

## Status
Aceita

## Contexto
O sistema deve buscar vulnerabilidades e contramedidas por componente. A
referência conceitual do curso (Fase 5, Aula 04) é o Azure Cognitive Search:
índice com campos filtráveis, carga de documentos, consultas com filtros e
facetas. O requisito do projeto é custo zero e execução offline.

## Decisão
Implementar o índice com SQLite FTS5, preservando o modelo conceitual do
serviço gerenciado: documentos de ameaça com campos filtráveis (componente,
categoria STRIDE, severidade), busca full-text e agregações por faceta. A
base de conhecimento (kb/stride_kb.yaml) versiona o conteúdo em formato
legível e referencia CWE por ameaça.

## Consequências
Positivas: zero dependência externa, latência local, base auditável em
YAML. Negativas: sem enriquecimento cognitivo nem sinônimos do serviço
gerenciado (fora do escopo do MVP); migração futura direta, pois o contrato
de consulta espelha o do Cognitive Search.
