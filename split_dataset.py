"""Separa o conjunto de validação (10%) do dataset gerado.

Uso:
    python split_dataset.py [dataset]
"""

import random
import shutil
import sys
from pathlib import Path

VALIDATION_FRACTION = 0.1
SEED = 42


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "dataset")
    images = sorted((root / "images/train").glob("*.png"))
    if not images:
        raise SystemExit(f"nenhuma imagem encontrada em {root}/images/train")

    random.seed(SEED)
    random.shuffle(images)
    validation_count = max(1, int(len(images) * VALIDATION_FRACTION))

    (root / "images/val").mkdir(parents=True, exist_ok=True)
    (root / "labels/val").mkdir(parents=True, exist_ok=True)
    for image_path in images[:validation_count]:
        label_path = root / "labels/train" / f"{image_path.stem}.txt"
        shutil.move(str(image_path), root / "images/val" / image_path.name)
        shutil.move(str(label_path), root / "labels/val" / label_path.name)

    print(f"val: {validation_count} | train: {len(images) - validation_count}")


if __name__ == "__main__":
    main()
