"""Treino do detector de componentes de arquitetura.

Configuração calibrada para o domínio de diagramas técnicos:
- ``imgsz=1280``: as arquiteturas de avaliação contêm ícones de ~40 px;
  resoluções menores destroem o sinal visual.
- Sem flips ou rotações: diagramas têm orientação semântica (fluxo de
  leitura); espelhar produziria exemplos irreais.
- ``scale``/``mosaic`` moderados e jitter de cor leve: aproximam o render
  sintético de screenshots reais (compressão, reamostragem).
"""

import argparse

from ultralytics import YOLO


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Treina (ou faz fine-tune do) detector de componentes de arquitetura.")
    parser.add_argument("--model", default="yolo11s.pt",
                        help="pesos iniciais: yolo11s.pt (do zero) ou best.pt de um treino anterior (fine-tune)")
    parser.add_argument("--data", default="dataset/data.yaml")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--patience", type=int, default=25)
    parser.add_argument("--name", default="threat_detector")
    parser.add_argument("--batch", type=int, default=4,
                        help="reduzir para 2 se OOM em imgsz=1280")
    args = parser.parse_args()

    model = YOLO(args.model)
    model.train(
        data=args.data,
        imgsz=1280,
        epochs=args.epochs,
        batch=args.batch,
        device=0,
        # workers baixo: o arquivo de paginacao do Windows nesta maquina e
        # pequeno (~4 GB) e cada worker carrega a stack CUDA inteira,
        # esgotando o limite de commit do sistema com workers=8 (padrao).
        workers=2,
        # cache=False: RAM insuficiente para cachear o dataset inteiro em
        # imgsz=1280 sem competir com a stack CUDA dos workers.
        cache=False,
        degrees=0.0, shear=0.0, perspective=0.0, flipud=0.0, fliplr=0.0,
        scale=0.4, translate=0.1, mosaic=0.6, close_mosaic=20,
        hsv_h=0.01, hsv_s=0.3, hsv_v=0.3,
        patience=args.patience,
        name=args.name,
    )
    metrics = model.val(imgsz=1280)
    print(metrics.box.maps)


if __name__ == "__main__":
    main()
