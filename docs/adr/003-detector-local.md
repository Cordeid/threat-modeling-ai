# ADR 003 — Detector YOLO local em vez de serviço gerenciado

## Status
Aceita

## Contexto
O curso (Fase 5) apresenta o Azure Custom Vision como caminho gerenciado
para detecção de objetos com dataset próprio. O projeto exige treino
supervisionado reprodutível, custo zero e controle sobre resolução de
entrada — os diagramas de avaliação contêm ícones de ~40 px.

## Decisão
Treinar YOLO11s localmente (GPU RTX 5070, PyTorch nightly cu128 para a
arquitetura Blackwell) com `imgsz=1280`. O fluxo conceitual permanece o
mesmo ensinado no curso — dataset próprio, anotação, treino iterativo — com
substituição da plataforma gerenciada por execução local.

Augmentation calibrada ao domínio: sem flips ou rotações (diagramas têm
orientação semântica); jitter de cor leve e mosaic moderado para aproximar
o render sintético de capturas de tela comprimidas.

## Consequências
Positivas: custo zero, sem limites de cota, controle de hiperparâmetros e
resolução, pesos versionáveis. Negativas: exige GPU local e gestão do
ambiente CUDA (documentada em requirements.txt).
