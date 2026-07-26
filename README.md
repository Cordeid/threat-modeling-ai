# Modelagem de Ameaças com IA — STRIDE a partir de Diagramas de Arquitetura

Hackathon — Pós-Tech IA para Devs (FIAP) · Fase 5

MVP que recebe a **imagem de um diagrama de arquitetura** (estilos AWS e Azure), detecta os componentes com um **modelo supervisionado treinado do zero** e gera automaticamente um **Relatório de Modelagem de Ameaças STRIDE** com vulnerabilidades e contramedidas específicas por componente.

## Rastreabilidade: objetivo do enunciado → implementação

| Objetivo | Onde está | Como funciona |
|---|---|---|
| 1. IA que interpreta o diagrama e identifica componentes | `analyze.py` (`detect`) + pesos treinados | YOLO11s fine-tunado detecta 14 classes funcionais (usuários, servidores, bancos, APIs, etc.) |
| 2. Relatório de Modelagem de Ameaças (STRIDE) | `src/stride_engine.py` | Motor mapeia componentes → 6 categorias STRIDE, calcula risco residual considerando controles presentes e gera Markdown/JSON |
| 3. Construir dataset de imagens de arquitetura | `generate_dataset.py` | Gerador sintético com ícones oficiais AWS/Azure (lib `diagrams`/Graphviz), 5 templates de arquitetura com variação aleatória + curadoria de diagramas reais |
| 4. Anotar o dataset | `generate_dataset.py` (automático) | A mesma fonte DOT é renderizada em PNG e JSON; as coordenadas do Graphviz viram bounding boxes YOLO **sem anotação manual** |
| 5. Treinar o modelo | `train.py` | YOLO11s, imgsz=1280 (ícones pequenos), augmentation de compressão/escala p/ domain gap, GPU local (RTX 5070) |
| 6. Sistema de busca de vulnerabilidades e contramedidas | `src/kb_search.py` + `kb/stride_kb.yaml` | Índice full-text local (SQLite FTS5) com **consultas filtráveis e facetas**, espelhando os conceitos do Azure Cognitive Search (Aula 04) |

## Arquitetura da solução

```
Imagem do diagrama (PNG/JPG)
        │
        ▼
[1] Detector supervisionado (YOLO11s treinado)          ← Objetivos 1, 3, 4, 5
        │  componentes + confiança + bounding boxes
        ▼
[2] Normalização → taxonomia de 14 classes funcionais
        │
        ▼
[3] Índice de vulnerabilidades (SQLite FTS5 + KB YAML)  ← Objetivo 6
        │  ameaças STRIDE + contramedidas por componente
        ▼
[4] Motor STRIDE: risco residual c/ controles presentes ← Objetivo 2
        │
        ▼
[5] Relatório (Markdown + JSON) · CLI e UI Streamlit
```

## Taxonomia (14 classes)

`user, internet_gateway, waf_shield, load_balancer, api_gateway, compute, serverless, database, cache, storage, queue_messaging, auth_identity, monitoring, external_service`

Decisões de mapeamento documentadas: motores de busca (Solr) → `database`; portais de desenvolvedor → `compute`; trust boundaries (VPC/subnets) não são classes de detecção — a exposição é inferida pela presença de `internet_gateway`/`user`/`waf_shield` (caixas tracejadas grandes são alvos ruins para detecção e degradariam o mAP).

## Como reproduzir

### Quickstart (usando o modelo já treinado)

O modelo final (`models/threat_detector_final.pt`) já vem versionado no repo —
não é preciso gerar dataset nem treinar nada para obter um relatório:

```bash
pip install -r requirements.txt  # ver nota do PyTorch cu128 no arquivo
python analyze.py --image arquitetura1.png --out relatorio.md
```

Os passos 1-3 abaixo (gerar dataset, splitar, treinar) só são necessários se
você quiser **retreinar do zero** — reproduzir o processo, não o resultado.

```bash
# 0. dependências
pip install -r requirements.txt  # ver nota do PyTorch cu128 no arquivo
# + Graphviz no sistema (apt install graphviz / winget install graphviz)
#   necessário só para os passos 1-2 (geração do dataset); não é preciso
#   para rodar analyze.py com o modelo já treinado

# 1-2. dataset sintético anotado automaticamente (objetivos 3 e 4)
python generate_dataset.py --n 2000 --out dataset --preview 10
python split_dataset.py dataset

# 3. treino (objetivo 5) — GPU
python train.py

# 4. avaliação: imagem → relatório (objetivos 1, 2 e 6)
# usa por padrão o modelo final (models/threat_detector_final.pt)
python analyze.py --image arquitetura_teste.png --out relatorio.md

# alternativa sem GPU/modelo: valida o motor STRIDE com detecções simuladas
python analyze.py --mock samples/figura1_mock.json --out relatorio.md

# 5. demo interativa
streamlit run app.py
```

## Modelo final

O modelo em produção (`models/threat_detector_final.pt`, default de `analyze.py`
e `app.py`) é o resultado de um processo iterativo de correção de domain gap
documentado em `docs/metricas_treino_v0.md`, `v1.md` e `v2.md`: distratores
não anotados (cadeados, logos, ícones de rede) para reduzir falsos positivos,
aninhamento profundo de clusters restrito ao template que reproduz o padrão
multi-AZ, degradação de screenshot, e um ablation study que isolou a
contribuição de cada mudança antes de decidir o que manter.

| Modelo | arquitetura1 Precision | arquitetura1 Recall | arquitetura2 Precision | arquitetura2 Recall |
|---|---|---|---|---|
| baseline (v0) | 72,4% | 100% | 33,3% | 30% |
| **final (promovido)** | **100%** | **100%** | **66,7%** | 20% |

Relatórios de exemplo gerados com o modelo final: `relatorio_arquitetura1.md`
e `relatorio_arquitetura2.md` (raiz do repo). Detalhes completos, incluindo o
ablation study e a justificativa de não incorporar os dados reais anotados
(diluição do ajuste fino num treino maior), em `docs/metricas_treino_v2.md`.

## Documentação de decisões (ADRs)

As decisões de arquitetura estão registradas em `docs/adr/` no formato
Architecture Decision Record: taxonomia funcional (001), dataset sintético com
anotação automática (002), detector local vs. serviço gerenciado (003) e
índice local de vulnerabilidades (004).

## Decisões de engenharia

- **Anotação automática**: o custo clássico de detecção supervisionada (anotar milhares de boxes) foi eliminado renderizando o mesmo grafo em PNG + JSON e convertendo as coordenadas do Graphviz (com correção do `pad` e escala derivada do próprio arquivo). QA por `--preview`.
- **imgsz=1280**: as arquiteturas de avaliação têm ícones de ~40–55 px; 640 px destruiria o sinal.
- **Sem flips/rotações** no augmentation: diagramas têm orientação semântica (fluxo de leitura).
- **Risco residual**: presença de WAF/Shield, IAM/KMS/Entra e CloudTrail/Monitor no diagrama reduz em um nível a severidade das categorias que esses controles mitigam (DoS/Tampering, Spoofing/EoP, Repudiation) — o relatório reconhece controles existentes em vez de só listar problemas.
- **Conexão com a Fase 5**: o índice de vulnerabilidades implementa localmente os conceitos do Azure Cognitive Search (índice, documentos, `$filter`, facetas — Aula 04); a gestão de segredos em produção seguiria o padrão Azure Key Vault (Aula 06); o fluxo de treino supervisionado com dataset próprio segue o paradigma do Custom Vision (Aula 03), substituído por YOLO local para custo zero e controle de hiperparâmetros.

## Estrutura do repositório

```
├── generate_dataset.py      # gerador sintético + anotação automática (obj. 3, 4)
├── split_dataset.py         # split train/val
├── prepare_dataset_v2.py    # combina sintético com dados reais anotados (Roboflow)
├── train.py                 # treino/fine-tune YOLO11s (obj. 5)
├── analyze.py               # CLI: imagem → relatório (obj. 1, 2, 6)
├── app.py                   # UI Streamlit (demo)
├── models/threat_detector_final.pt  # modelo final promovido (único .pt versionado)
├── relatorio_arquitetura1.md / relatorio_arquitetura2.md  # exemplos oficiais
├── kb/stride_kb.yaml        # base de conhecimento STRIDE (obj. 6)
├── src/kb_search.py         # índice de busca (SQLite FTS5) (obj. 6)
├── src/stride_engine.py     # motor STRIDE + relatório (obj. 2)
├── samples/                 # detecções simuladas p/ teste do motor
└── docs/
    ├── adr/                       # decisões de arquitetura (ADRs)
    ├── metricas_treino_v0.md      # treino do zero, baseline
    ├── metricas_treino_v1.md      # correção de domain gap + ablation study
    ├── metricas_treino_v2.md      # tentativa com dados reais + decisão final
    └── experimentos/               # relatórios de variantes testadas (histórico)
```
