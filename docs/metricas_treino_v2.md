# Métricas de treino — v2 (sintético + dados reais anotados)

Modelo: fine-tune de `runs/detect/threat_detector/weights/best.pt` (v0, **não**
o v1) sobre `dataset_v2` — combinação de 2500 imagens sintéticas (config
equivalente ao `abl_b` do ablation study: distratores + degrade + aninhamento
profundo restrito a `template_multi_az`) com 12 imagens reais anotadas no
Roboflow (`dados_reais_anotados/`, export YOLOv8, 13 das 14 classes
presentes).

## Split e composição do dataset (`prepare_dataset_v2.py`)

- Reais: 12 imagens → **9 treino / 3 validação** (`--real-val-count 3`),
  sobreamostragem 10x no treino (90 imagens).
- Sintético: 2500 imagens, inteiro no treino (nenhuma reservada para val).
- **Treino combinado: 2590 imagens** (2500 sintéticas + 90 reais oversampled).
- **Validação: 3 imagens, 100% reais** — a métrica que importa deixou de ser
  otimista por construção (v0/v1 validavam contra a mesma distribuição
  generativa do treino).

### Instâncias por classe no treino combinado

| Classe | Instâncias |
|---|---|
| compute | 3738 |
| database | 2393 |
| user | 2520 |
| storage | 1851 |
| serverless | 1470 |
| external_service | 1624 |
| load_balancer | 1730 |
| auth_identity | 1465 |
| api_gateway | 1290 |
| monitoring | 1246 |
| queue_messaging | 1263 |
| waf_shield | 1107 |
| internet_gateway | 799 |
| cache | 699 |

### Instâncias por classe na validação (3 imagens, 100% reais)

`compute`: 14, `storage`: 14, `database`: 11, `external_service`: 9,
`internet_gateway`: 4, `user`: 3, `waf_shield`: 2, `monitoring`: 1 —
**`load_balancer`, `api_gateway`, `serverless`, `cache`, `queue_messaging`:
0 instâncias** (ver Limitações).

## Hiperparâmetros

| Parâmetro | Valor |
|---|---|
| `model` inicial | `runs/detect/threat_detector/weights/best.pt` (v0) |
| `imgsz` | 1280 |
| `batch` | 4 (sem OOM, fallback para 2 não foi necessário) |
| `workers` | 2 |
| `cache` | False |
| `epochs` | 30 |
| `patience` | 25 |
| `name` | `threat_detector_v2` |

Métricas internas (val = 3 imagens reais, ruidosas por causa do tamanho):
precision/recall oscilam bastante epoch a epoch (epoch 10: P=0,535 R=0,480;
epoch 20: P=0,799 R=0,305; epoch 30: P=0,558 R=0,504) — muito diferente da
curva suave e saturada da v0/v1 porque agora a validação é real, pequena e
sem a mesma distribuição do treino.

## Avaliação nas arquiteturas reais: v0 vs v1 vs v2

Mesma metodologia dos documentos anteriores (ground truth manual + matching
por proximidade de centro e classe).

| Modelo | arq1 Precision | arq1 Recall | arq2 Precision | arq2 Recall |
|---|---|---|---|---|
| v0 | 72,4% (21/29) | 100% | 33,3% (3/9) | 30% (3/10) |
| v1 (`abl_b`, melhor variante do ablation) | **100%** (21/21) | 100% | **66,7%** (2/3) | 20% (2/10) |
| v2 (sintético + reais) | 91,3% (21/23) | 100% | 33,3% (3/9) | 30% (3/10) |

## Decisão: v2 NÃO promovido

Regra combinada: promover só se v2 igualar ou superar o melhor resultado
anterior em arquitetura2 **sem** regredir arquitetura1. v2 regride em ambos
os critérios de comparação com o melhor modelo até agora (`abl_b`):

- arquitetura2: precision cai de 66,7% para 33,3% (recall sobe de 20% para
  30%, mas não compensa a queda de precision).
- arquitetura1: precision cai de 100% para 91,3% (2 falsos positivos que não
  existiam no `abl_b`).

Curiosamente, os números de v2 em arquitetura2 são **idênticos aos da v0**
(mesmo tp/fp/fn) — os dados reais (9 imagens, 90 após oversample, ~3,5% do
treino combinado de 2590) não foram suficientes para mover a agulha além do
que o fine-tune sintético sozinho já fazia, e a escala maior deste treino
(2500 imagens/30 epochs vs. 800/12 do `abl_b`) parece ter reintroduzido parte
do ruído que o `abl_b` evitava. Modelo final continua sendo o melhor
candidato promovível manualmente entre os avaliados (`abl_b`), mas nenhuma
promoção automática de pesos foi feita nesta sessão — `analyze.py`/`app.py`
seguem apontando para `runs/detect/threat_detector/weights/best.pt` (v0).

## Decisão final do projeto: `abl_b` promovido como modelo de produção

Com v2 descartado, a comparação entre todos os candidatos avaliados nas
sessões 2 e 3 mostra que **nenhum treino sobre dataset maior superou o
`abl_b`** (dataset pequeno de ablation: n=800, 12 epochs, distratores +
degrade + aninhamento restrito a `template_multi_az`, sem dados reais). Ele
é o único modelo com 100% de precision e recall em arquitetura1 e o melhor
em precision na arquitetura2 entre todos os candidatos testados.

Justificativa da escolha (e por que v2 não superou): os dados reais
disponíveis (12 imagens, 9 no treino) são poucos demais para o peso que
receberam via oversampling 10x dentro de um treino de 2500 imagens
sintéticas — a fração real efetiva (~3,5% do treino) foi pequena demais para
ensinar sinal novo, e o volume maior de epochs/imagens sintéticas nesse
treino maior parece ter **diluído** o ajuste fino que o `abl_b` tinha
alcançado com um treino mais enxuto. Em vez de reintroduzir esse ruído, a
decisão foi manter o modelo mais simples e comprovadamente melhor.

Pesos promovidos: `runs/detect/abl_b/weights/best.pt` →
`models/threat_detector_final.pt` (commitado no repositório como entregável
— exceção aberta em `.gitignore` só para este arquivo). `analyze.py` e
`app.py` foram atualizados para usar esse caminho como default.

### Tabela comparativa final (resultado consolidado do projeto)

| Modelo | arq1 Precision | arq1 Recall | arq2 Precision | arq2 Recall |
|---|---|---|---|---|
| v0 (baseline, dataset original) | 72,4% (21/29) | 100% | 33,3% (3/9) | 30% (3/10) |
| **abl_b — MODELO FINAL PROMOVIDO** | **100%** (21/21) | **100%** | **66,7%** (2/3) | 20% (2/10) |
| v2 (sintético 2500 + reais, descartado) | 91,3% (21/23) | 100% | 33,3% (3/9) | 30% (3/10) |

Relatórios de exemplo gerados com o modelo final, para a banca:
`relatorio_arquitetura1.md` e `relatorio_arquitetura2.md` (raiz do repo).

## Limitações

- **Val interna pequena (3 imagens)**: metade das classes ficam sem nenhuma
  instância de validação (`load_balancer`, `api_gateway`, `serverless`,
  `cache`, `queue_messaging`) — a métrica interna de precision/recall por
  época não tem esse sinal e é ruidosa por natureza da amostra pequena.
- **`api_gateway` sem nenhum dado real**: 0 instâncias em todas as 12 imagens
  anotadas até agora. A classe é coberta inteiramente pelo sintético; a
  qualidade de detecção dela em imagens reais permanece desconhecida até
  que exemplos reais sejam anotados.
- **Recall residual em arquitetura2**: nenhum modelo avaliado até agora
  (v0/v1/v2) passa de 30% de recall nessa arquitetura. O ablation study já
  havia identificado que a queda de recall é um efeito de qualquer
  fine-tune adicional a partir do checkpoint v0 (deriva de pesos), não uma
  causa isolável nas mudanças de dataset - os 12 exemplos reais atuais
  (poucos, e com 9 no treino oversampled apenas 10x) não foram suficientes
  para reverter isso. Mais dados reais anotados, com maior diversidade de
  layout tipo "API management" (o padrão da arquitetura2), são o próximo
  passo mais provável de gerar ganho real.
