# Métricas de treino — v0

Modelo: YOLO11s (`yolo11s.pt`), 14 classes funcionais (`src/taxonomy.py`).
Hardware: RTX 5070 (12 GB VRAM), Windows, PyTorch nightly cu128.

Treino interrompido manualmente na epoch 10 (de 100 configuradas): saturação
confirmada por medição direta de GPU (85-94% de uso, 181W) e por mAP50-95
estável em ~0.995 desde a epoch 6. O dataset sintético não tem variância
suficiente para justificar epochs adicionais — ver "Limitações da validação
sintética" abaixo.

## Hiperparâmetros finais

| Parâmetro | Valor |
|---|---|
| `imgsz` | 1280 |
| `batch` | 4 |
| `workers` | 2 |
| `cache` | False |
| `epochs` (configurado) | 100 |
| `patience` | 25 |
| augmentation geométrico | flips/rotação desativados (`degrees=0`, `shear=0`, `perspective=0`, `flipud=0`, `fliplr=0`) |
| `optimizer` | auto → AdamW (lr0=0.000556, momentum=0.9) |

`batch=4` e `workers=2` foram fixados após OOM em `batch=8` e esgotamento do
limite de paginação do Windows com `workers=8` (padrão) — ver seção seguinte.

## Métricas por epoch (`runs/detect/threat_detector/results.csv`)

| Epoch | Precision | Recall | mAP50 | mAP50-95 | val/box_loss | val/cls_loss |
|---|---|---|---|---|---|---|
| 1 | 0.998 | 0.999 | 0.995 | 0.982 | 0.217 | 0.313 |
| 2 | 0.998 | 0.999 | 0.995 | 0.981 | 0.226 | 0.229 |
| 3 | 0.994 | 0.997 | 0.995 | 0.993 | 0.172 | 0.198 |
| 4 | 0.998 | 0.9998 | 0.995 | 0.993 | 0.153 | 0.150 |
| 5 | 0.999 | 1.000 | 0.995 | 0.993 | 0.171 | 0.157 |
| 6 | 0.999 | 1.000 | 0.995 | 0.995 | 0.138 | 0.135 |
| 7 | 0.999 | 1.000 | 0.995 | 0.994 | 0.125 | 0.126 |
| 8 | 0.999 | 1.000 | 0.995 | 0.995 | 0.121 | 0.125 |
| 9 | 0.999 | 1.000 | 0.995 | 0.995 | 0.106 | 0.107 |
| 10 | 0.999 | 1.000 | 0.995 | 0.995 | 0.105 | 0.106 |

Best checkpoint salvo em `runs/detect/threat_detector/weights/best.pt`
(caminho absoluto: `C:\Users\DIEGO\Documents\git\threat-modeling-ai\runs\detect\threat_detector\weights\best.pt`).

## Correções de ambiente aplicadas

- **Barras invertidas antes do `dot -Tjson`** (commit `613b0b6`): caminhos de
  ícone da lib `diagrams` misturam `\` e `/` no Windows; o Graphviz corrompe
  o draw op de imagem quando há `\` no atributo `image`, gerando JSON
  inválido na extração de bounding boxes (a renderização PNG não era
  afetada). Corrigido normalizando os separadores antes de chamar `dot`.
- **Caminho absoluto em `data.yaml`**: o `settings.json` global do
  Ultralytics (`%APPDATA%\Ultralytics\settings.json`) tem `datasets_dir`
  apontando para `C:\Users\DIEGO\Documents\git\datasets`, de outro projeto.
  Um `path: .` relativo em `data.yaml` era resolvido contra esse
  `datasets_dir` errado em vez do diretório do projeto. Corrigido gerando
  `data.yaml` com o caminho absoluto do dataset (`generate_dataset.py`,
  `write_dataset_config`).
- **OOM com `batch=8`**: em `imgsz=1280`, `batch=8` esgotava a VRAM da
  RTX 5070 (12 GB). Reduzido para `batch=4`.
- **Limite de paginação do Windows com `workers=8`**: o arquivo de paginação
  desta máquina é pequeno (~4 GB) e cada worker do `DataLoader` carrega a
  stack CUDA inteira; com `workers=8` (padrão) o commit limit do sistema
  estourava. Reduzido para `workers=2` e `cache=False` (cache em RAM
  competiria pelo mesmo limite).

## Limitações da validação sintética

Treino e validação vêm da mesma distribuição generativa
(`generate_dataset.py`): os mesmos templates de ícone, o mesmo pipeline de
renderização e o mesmo processo de extração de bounding boxes via
`dot -Tjson`. O mAP50-95 de 0.995 é portanto **otimista por construção** —
mede a capacidade do modelo de ajustar essa distribuição sintética
específica, não a capacidade de generalizar para diagramas reais com estilos
de ícone, resolução e ruído visual diferentes.

A avaliação de generalização efetiva será feita separadamente, nas
arquiteturas de teste fornecidas no enunciado do hackathon, que não fazem
parte do dataset de treino/validação sintético.
