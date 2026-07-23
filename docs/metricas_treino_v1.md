# Métricas de treino — v1 (fine-tune de correção de domain gap)

Modelo: fine-tune de `runs/detect/threat_detector/weights/best.pt` (v0) sobre
`dataset_v1` (2500 imagens, 2250 treino / 250 val), gerado com as 3 correções
da sessão 3 (`generate_dataset.py`): distratores não anotados (cadeados,
logos, ícones de rede, labels soltos, setas decorativas), aninhamento de
clusters até 4 níveis, e degradação de screenshot (`--degrade`, ~40% das
imagens: JPEG quality 50-80, downscale+upscale, ruído gaussiano).

## Hiperparâmetros

| Parâmetro | Valor |
|---|---|
| `model` inicial | `runs/detect/threat_detector/weights/best.pt` (v0, não do zero) |
| `imgsz` | 1280 |
| `batch` | 4 |
| `workers` | 2 |
| `cache` | False |
| `epochs` | 30 |
| `patience` | 25 |
| augmentation geométrico | mesmo de v0: flips/rotação desativados |
| `name` | `threat_detector_v1` |

## Métricas por epoch (validação sintética, `dataset_v1`)

| Epoch | Precision | Recall | mAP50 | mAP50-95 | val/box_loss | val/cls_loss |
|---|---|---|---|---|---|---|
| 1 | 0.999 | 0.999 | 0.995 | 0.995 | 0.110 | 0.107 |
| 5 | 1.000 | 1.000 | 0.995 | 0.995 | 0.104 | 0.107 |
| 10 | 0.999 | 1.000 | 0.995 | 0.995 | 0.089 | 0.089 |
| 15 | 1.000 | 1.000 | 0.995 | 0.995 | 0.082 | 0.082 |
| 20 | 1.000 | 1.000 | 0.995 | 0.995 | 0.068 | 0.066 |
| 25 | 1.000 | 1.000 | 0.995 | 0.995 | 0.066 | 0.059 |
| 30 | 1.000 | 1.000 | 0.995 | 0.995 | 0.055 | 0.049 |

Mesma limitação da v0 documentada em `docs/metricas_treino_v0.md`: val vem da
mesma distribuição generativa do treino, então essas métricas são otimistas
por construção. A avaliação que importa é a de generalização, abaixo.

## Avaliação de generalização: v0 vs v1 nas arquiteturas reais

Metodologia: ground truth anotado manualmente por inspeção visual das duas
imagens (`arquitetura1.png`, `arquitetura2.png`), cruzando cada detecção do
relatório v0 já existente com a posição real do componente na imagem.
Detecção e ground truth são casados por proximidade do centro do bounding
box (limite 60px) + comparação de classe; um casamento de classe errada
conta como FP (a detecção) e FN (o componente real) simultaneamente.

| Arquitetura | Métrica | v0 | v1 |
|---|---|---|---|
| arquitetura1 | Precision | 72,4% (21/29) | **95,5% (21/22)** |
| arquitetura1 | Recall | 100% (21/21) | 100% (21/21) |
| arquitetura2 | Precision | 33,3% (3/9) | 28,6% (2/7) |
| arquitetura2 | Recall | 30% (3/10) | 20% (2/10) |

### arquitetura1: melhora clara

Falsos positivos caíram de 8 para 1. Os cadeados de subnet — antes
classificados como storage/cache — deixaram de gerar detecção quase por
completo, confirmando que os distratores não anotados resolveram a causa
raiz nº 1.

### arquitetura2: regressão, não resolvida

Precision e recall pioraram. Comparando detecção a detecção:

- `Logic Apps` (compute), corretamente detectado em v0, passou a ser
  classificado como `storage` em v1 — regressão nova, não existia antes.
- `Azure services` e o ícone de pessoa (`Consume API documentation`) deixaram
  de ser detectados por completo (v0 ao menos os detectava, ainda que com
  classe errada).
- Dos 4 `external_service` da "Backend Systems", nenhum foi classificado
  corretamente em v1 (mesma falha da v0, sem melhora).

Hipótese: `arquitetura2.png` é um render vetorial limpo (guia de referência
Microsoft), sem artefatos de compressão — o oposto do perfil que o
`--degrade` foi desenhado para aproximar (`arquitetura1.png`, que já tem
aparência de screenshot). Aplicar degradação em ~40% do dataset pode ter
deslocado o modelo para longe das estatísticas de imagem "limpas" que
`arquitetura2.png` exibe, trocando uma causa de domain gap por outra em
sentido oposto. Não investigado a fundo nesta sessão — decisão sobre como
corrigir (reduzir taxa/intensidade de degradação, balancear com mais
exemplos "limpos", ou mais epochs) fica para a próxima sessão.
