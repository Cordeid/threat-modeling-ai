"""Treino do detector de componentes de arquitetura.

Configuração calibrada para o domínio de diagramas técnicos:
- ``imgsz=1280``: as arquiteturas de avaliação contêm ícones de ~40 px;
  resoluções menores destroem o sinal visual.
- Sem flips ou rotações: diagramas têm orientação semântica (fluxo de
  leitura); espelhar produziria exemplos irreais.
- ``scale``/``mosaic`` moderados e jitter de cor leve: aproximam o render
  sintético de screenshots reais (compressão, reamostragem).
"""

from ultralytics import YOLO


def main() -> None:
    model = YOLO("yolo11s.pt")
    model.train(
        data="dataset/data.yaml",
        imgsz=1280,
        epochs=100,
        batch=4,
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
        patience=25,
        name="threat_detector",
    )
    metrics = model.val(imgsz=1280)
    print(metrics.box.maps)


if __name__ == "__main__":
    main()
