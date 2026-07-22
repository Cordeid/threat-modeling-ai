# ADR 002 — Dataset sintético com anotação automática

## Status
Aceita

## Contexto
Detecção supervisionada exige dataset anotado com bounding boxes. Anotação
manual de milhares de componentes é inviável no prazo de um hackathon com
equipe de uma pessoa. Datasets públicos avaliados (Roboflow Universe:
ACMattos 6.2k, Steven Kuo 1k) são AWS-cêntricos, usam taxonomia por serviço
e não cobrem o estilo Azure presente na avaliação.

## Decisão
Gerar o dataset programaticamente com a biblioteca `diagrams` (iconografia
oficial AWS e Azure) sobre Graphviz, extraindo as anotações da própria
renderização: a mesma fonte DOT é renderizada em PNG e em JSON, e as
posições dos nós são convertidas em bounding boxes YOLO.

Detalhe de implementação relevante: o PNG inclui a margem `pad` do grafo,
ausente do bounding box do JSON; a escala é derivada das dimensões reais da
imagem, tornando a conversão independente de DPI.

Cinco templates de arquitetura com variação aleatória de composição, direção
e densidade cobrem os padrões das arquiteturas de avaliação (multi-AZ denso
e gestão de APIs esparso).

## Consequências
Positivas: custo de anotação zero, anotações geometricamente exatas, volume
ilimitado, cobertura AWS+Azure. Negativas: domain gap em relação a
screenshots reais (mitigado com augmentation de degradação e fine-tune com
imagens reais quando necessário). Auditoria por amostragem via `--preview`.
