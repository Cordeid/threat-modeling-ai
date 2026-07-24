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

Hipótese original (não confirmada, ver ablation study abaixo): `--degrade`
teria deslocado o modelo para longe das estatísticas "limpas" de
`arquitetura2.png`. O ablation study isolou as 3 variáveis e mostrou uma
causa mais específica.

## Ablation study: isolando a causa da regressão em arquitetura2

Para não "gerar dataset no escuro", 3 datasets pequenos (n=800, fine-tune de
12 epochs a partir do mesmo `best.pt` v0) isolaram cada mudança:

| Modelo | Config | arq1 Precision | arq1 Recall | arq2 Precision | arq2 Recall |
|---|---|---|---|---|---|
| v0 | baseline | 72,4% (21/29) | 100% | 33,3% (3/9) | 30% (3/10) |
| v1 | distratores+aninhamento+degrade (n=2500, 30ep) | 95,5% (21/22) | 100% | 28,6% (2/7) | 20% (2/10) |
| abl_a | distratores+aninhamento, **sem** degrade | 95,5% (21/22) | 100% | 40,0% (2/5) | 20% (2/10) |
| abl_b | degrade+distratores, aninhamento **revertido p/ v0** | **100% (21/21)** | 100% | **66,7% (2/3)** | 20% (2/10) |
| abl_c | degrade+aninhamento, **sem** distratores | 80,8% (21/26) | 100% | 25,0% (2/8) | 20% (2/10) |

Conclusões:

- **A melhora de precision em arquitetura1 é causada pelos distratores**, não
  pelo aninhamento nem pela degradação. `abl_c` (única variante sem
  distratores) é a pior do grupo em arquitetura1 (80,8%, 5 FP) apesar de ter
  degrade+aninhamento; todas as variantes com distratores ficam em ≥95,5%.
- **A queda de recall em arquitetura2 (30%→20%) não é causada por nenhuma das
  3 mudanças especificamente** — ela aparece igualmente em `abl_a`, `abl_b`,
  `abl_c` e `v1`, ou seja, em qualquer variante que passe por fine-tune
  adicional a partir do checkpoint v0. A hipótese mais provável é deriva de
  pesos ("catastrophic forgetting" parcial): o v0 acertava 3/10 componentes
  reais em arquitetura2 por um ajuste frágil que qualquer fine-tune adicional
  desfaz, independente do dataset usado. Corrigir isso provavelmente exige
  dados reais (fine-tune com imagens reais anotadas), não mais augmentation
  sintética.
- **O aninhamento profundo piora a precision em arquitetura2** (mais falsos
  positivos): `abl_b` (aninhamento revertido para o nível da v0) tem o melhor
  resultado do grupo em arquitetura2 (66,7% precision, 1 FP); `abl_c`
  (aninhamento presente, sem distratores) tem o pior (25%, 6 FP). Hipótese:
  o aninhamento denso favorece o padrão multi-AZ/dense da arquitetura1, mas o
  layout esparso da arquitetura2 ("Backend Systems" com poucas caixas) sofre
  mais com um modelo enviesado para esperar clusters densos.

Recomendação para a próxima sessão: manter distratores (resolve a causa raiz
nº1 sem efeito colateral negativo observado); reconsiderar o aninhamento
profundo generalizado — talvez restringi-lo aos templates que imitam
arquitetura1 (multi-AZ) e manter `template_api_management` mais raso, já que
é o template que mais se parece com arquitetura2; e não esperar que mais
augmentation sintética resolva o recall de arquitetura2 — isso parece exigir
imagens reais anotadas (`dados_reais/`, já presente no repo mas ainda não
usado no pipeline de treino).
