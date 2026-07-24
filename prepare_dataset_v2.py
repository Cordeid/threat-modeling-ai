"""Combina o dataset sintético (v2) com imagens reais anotadas no Roboflow.

Lê um export YOLOv8 do Roboflow (``dados_reais_anotados/``, com um
``data.yaml`` e subpastas ``<split>/images`` + ``<split>/labels``), valida a
ordem de classes desse export contra ``src/taxonomy.py`` e remapeia os ids
dos arquivos ``.txt`` quando divergem. O split train/valid/test do próprio
Roboflow é ignorado: as imagens reais são re-embaralhadas e divididas aqui.

A validação (métrica que importa) passa a ser 100% imagens reais — o
sintético inteiro vai para o treino, evitando repetir o problema já
documentado (val sintético é otimista por construção, mesma distribuição
do treino). As imagens reais de treino são sobreamostradas (``--oversample``)
para compensar serem uma fração pequena do dataset combinado.

Uso:
    python prepare_dataset_v2.py --synth dataset_v2_synth \
        --real dados_reais_anotados --out dataset_v2
"""

from __future__ import annotations

import argparse
import logging
import random
import shutil
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from generate_dataset import write_dataset_config
from src.taxonomy import CLASSES

logger = logging.getLogger(__name__)

REAL_VAL_FRACTION = 0.5
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png")


def load_real_class_order(real_root: Path) -> list[str]:
    """Lê ``names`` do data.yaml do export Roboflow (lista ou dict id->nome)."""
    data_yaml_path = real_root / "data.yaml"
    if not data_yaml_path.exists():
        raise SystemExit(f"data.yaml não encontrado em {real_root}")
    names = yaml.safe_load(data_yaml_path.read_text(encoding="utf-8"))["names"]
    if isinstance(names, dict):
        names = [names[i] for i in sorted(names, key=int)]
    return list(names)


def build_class_remap(real_names: list[str]) -> dict[int, int]:
    """Mapeia id do export Roboflow -> id de src.taxonomy.CLASSES pelo nome.

    A taxonomia é a fonte única de verdade (CLAUDE.md); o export não pode
    introduzir classes que não existem nela.
    """
    unknown = sorted(set(real_names) - set(CLASSES))
    if unknown:
        raise SystemExit(
            f"classes do export ausentes em src/taxonomy.py: {unknown}")
    return {old_id: CLASSES.index(name) for old_id, name in enumerate(real_names)}


def remap_label_text(text: str, remap: dict[int, int]) -> str:
    lines = []
    for line in text.strip().splitlines():
        if not line.strip():
            continue
        parts = line.split()
        parts[0] = str(remap[int(parts[0])])
        lines.append(" ".join(parts))
    return "\n".join(lines)


def find_real_pairs(real_root: Path) -> list[tuple[Path, Path]]:
    """Varre todos os splits do export Roboflow (train/valid/test) e junta
    tudo em um único pool - o split usado daqui pra frente é o nosso, não o
    do Roboflow."""
    pairs: list[tuple[Path, Path]] = []
    for images_dir in sorted(real_root.glob("*/images")):
        labels_dir = images_dir.parent / "labels"
        for image_path in sorted(images_dir.iterdir()):
            if image_path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            label_path = labels_dir / f"{image_path.stem}.txt"
            if not label_path.exists():
                logger.warning("sem label para %s, pulando", image_path.name)
                continue
            pairs.append((image_path, label_path))
    return pairs


def copy_pair(image_path: Path, label_path: Path, images_dir: Path,
             labels_dir: Path, remap: dict[int, int] | None, dest_stem: str) -> None:
    shutil.copy2(image_path, images_dir / f"{dest_stem}{image_path.suffix}")
    dest_label = labels_dir / f"{dest_stem}.txt"
    if remap is not None:
        dest_label.write_text(remap_label_text(label_path.read_text(encoding="utf-8"), remap),
                              encoding="utf-8")
    else:
        shutil.copy2(label_path, dest_label)


def count_classes(labels_dir: Path) -> dict[str, int]:
    counts = {name: 0 for name in CLASSES}
    for label_path in labels_dir.glob("*.txt"):
        for line in label_path.read_text(encoding="utf-8").strip().splitlines():
            if not line.strip():
                continue
            counts[CLASSES[int(line.split()[0])]] += 1
    return counts


def count_classes_in_pairs(pairs: list[tuple[Path, Path]],
                           remap: dict[int, int]) -> dict[str, int]:
    """Conta instâncias por classe (já remapeada) sem copiar/escrever nada."""
    counts = {name: 0 for name in CLASSES}
    for _, label_path in pairs:
        for line in label_path.read_text(encoding="utf-8").strip().splitlines():
            if not line.strip():
                continue
            counts[CLASSES[remap[int(line.split()[0])]]] += 1
    return counts


def render_audit_preview(image_path: Path, label_path: Path, remap: dict[int, int],
                         destination: Path) -> None:
    """Desenha as boxes (já remapeadas para a taxonomia) sobre a imagem real."""
    image = Image.open(image_path).convert("RGB")
    draw = ImageDraw.Draw(image)
    width, height = image.size
    for line in label_path.read_text(encoding="utf-8").strip().splitlines():
        if not line.strip():
            continue
        class_id, cx, cy, w, h = (float(v) for v in line.split()[:5])
        class_name = CLASSES[remap[int(class_id)]]
        x0, y0 = (cx - w / 2) * width, (cy - h / 2) * height
        x1, y1 = (cx + w / 2) * width, (cy + h / 2) * height
        draw.rectangle([x0, y0, x1, y1], outline="red", width=3)
        draw.text((x0, max(0, y0 - 14)), class_name, fill="red")
    image.save(destination)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Combina dataset sintético com imagens reais anotadas em dataset_v2.")
    parser.add_argument("--synth", type=Path, default=Path("dataset_v2_synth"),
                        help="dataset sintético gerado por generate_dataset.py (não splitado)")
    parser.add_argument("--real", type=Path, default=Path("dados_reais_anotados"),
                        help="export YOLOv8 do Roboflow")
    parser.add_argument("--out", type=Path, default=Path("dataset_v2"))
    parser.add_argument("--oversample", type=int, default=10,
                        help="quantas cópias de cada imagem real de treino entram no dataset")
    parser.add_argument("--audit-previews", type=int, default=3,
                        help="quantas imagens reais com boxes desenhadas salvar para auditoria")
    parser.add_argument("--real-val-count", type=int, default=None,
                        help="quantidade absoluta de imagens reais para validação "
                             "(sobrepõe REAL_VAL_FRACTION); o resto vai para o treino")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    random.seed(args.seed)

    if not args.real.exists():
        raise SystemExit(f"diretório de dados reais não encontrado: {args.real}")

    real_names = load_real_class_order(args.real)
    remap = build_class_remap(real_names)
    if remap == {i: i for i in remap}:
        logger.info("ordem de classes do export já bate com src.taxonomy - sem remapeamento")
    else:
        logger.info("remapeando ids do export para a taxonomia: %s", remap)

    pairs = find_real_pairs(args.real)
    if not pairs:
        raise SystemExit(f"nenhum par imagem+label encontrado em {args.real}")
    random.shuffle(pairs)

    total_counts = count_classes_in_pairs(pairs, remap)
    zero_count = [name for name, n in total_counts.items() if n == 0]
    low_count = [name for name, n in total_counts.items() if 0 < n < 5]
    logger.info("imagens reais: %d", len(pairs))
    logger.info("instâncias totais: %d", sum(total_counts.values()))
    logger.info("instâncias por classe (dados reais): %s", total_counts)
    if low_count:
        logger.warning("classes com menos de 5 instâncias: %s", low_count)
    if zero_count:
        logger.warning("classes sem nenhuma instância nos dados reais: %s", zero_count)

    if args.audit_previews:
        preview_dir = args.out / "real_audit_previews"
        preview_dir.mkdir(parents=True, exist_ok=True)
        for image_path, label_path in pairs[:args.audit_previews]:
            render_audit_preview(image_path, label_path, remap,
                                 preview_dir / f"{image_path.stem}_preview.png")
        logger.info("%d previews de auditoria salvas em %s",
                   min(args.audit_previews, len(pairs)), preview_dir)

    if not (args.synth / "images" / "train").exists():
        logger.warning("dataset sintético não encontrado em %s - combinação pulada "
                       "(rode de novo depois de gerar o sintético)", args.synth)
        return

    split_point = (args.real_val_count if args.real_val_count is not None
                  else round(len(pairs) * REAL_VAL_FRACTION))
    real_val = pairs[:split_point]
    real_train = pairs[split_point:]

    images_train = args.out / "images" / "train"
    labels_train = args.out / "labels" / "train"
    images_val = args.out / "images" / "val"
    labels_val = args.out / "labels" / "val"
    for directory in (images_train, labels_train, images_val, labels_val):
        directory.mkdir(parents=True, exist_ok=True)

    synth_images = sorted((args.synth / "images" / "train").glob("*.png"))
    for image_path in synth_images:
        label_path = args.synth / "labels" / "train" / f"{image_path.stem}.txt"
        shutil.copy2(image_path, images_train / image_path.name)
        shutil.copy2(label_path, labels_train / f"{image_path.stem}.txt")

    for image_path, label_path in real_val:
        copy_pair(image_path, label_path, images_val, labels_val, remap,
                  dest_stem=f"real_{image_path.stem}")

    for image_path, label_path in real_train:
        for copy_index in range(args.oversample):
            copy_pair(image_path, label_path, images_train, labels_train, remap,
                      dest_stem=f"real_{image_path.stem}__x{copy_index}")

    write_dataset_config(args.out)

    real_train_total = len(real_train) * args.oversample
    logger.info("sintético (treino): %d imagens", len(synth_images))
    logger.info("reais: %d total -> %d validação, %d treino (x%d oversample = %d imagens)",
               len(pairs), len(real_val), len(real_train), args.oversample, real_train_total)
    logger.info("treino combinado: %d imagens", len(synth_images) + real_train_total)
    logger.info("instâncias por classe (treino): %s", count_classes(labels_train))
    logger.info("instâncias por classe (val, 100%% real): %s", count_classes(labels_val))


if __name__ == "__main__":
    main()
