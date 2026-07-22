"""Pipeline de análise: diagrama de arquitetura -> relatório STRIDE.

Etapas: detecção supervisionada dos componentes (YOLO), consulta de ameaças
e contramedidas no índice, cálculo de risco residual e geração do relatório
em Markdown e JSON.

Uso:
    python analyze.py --image arquitetura.png --weights runs/detect/threat_detector/weights/best.pt
    python analyze.py --mock samples/figura1_mock.json   # valida o motor sem modelo
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from src.kb_search import ThreatIndex
from src.stride_engine import StrideEngine
from src.taxonomy import CLASSES

logger = logging.getLogger(__name__)


def detect_components(image_path: Path, weights: Path, confidence: float,
                      image_size: int) -> list[dict]:
    """Executa o detector treinado e normaliza a saída do modelo."""
    from ultralytics import YOLO

    result = YOLO(str(weights)).predict(
        str(image_path), conf=confidence, imgsz=image_size, verbose=False)[0]
    return [{
        "class": CLASSES[int(box.cls)],
        "confidence": round(float(box.conf), 4),
        "bbox": [round(coord, 1) for coord in box.xyxy[0].tolist()],
    } for box in result.boxes]


def load_mock_detections(mock_path: Path) -> list[dict]:
    return json.loads(mock_path.read_text(encoding="utf-8"))


def write_outputs(report: str, analysis: dict, detections: list[dict],
                  output_path: Path) -> None:
    output_path.write_text(report, encoding="utf-8")
    structured = {
        "detections": detections,
        "summary": {key: (dict(value) if isinstance(value, dict) or
                          hasattr(value, "keys") else value)
                    for key, value in analysis.items() if key != "findings"},
        "findings": analysis["findings"],
    }
    output_path.with_suffix(".json").write_text(
        json.dumps(structured, ensure_ascii=False, indent=2, default=dict),
        encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera o relatório STRIDE a partir de um diagrama de arquitetura.")
    parser.add_argument("--image", type=Path,
                        help="imagem do diagrama (png/jpg)")
    parser.add_argument("--weights", type=Path,
                        default=Path("runs/detect/threat_detector/weights/best.pt"))
    parser.add_argument("--conf", type=float, default=0.35,
                        help="confiança mínima das detecções")
    parser.add_argument("--imgsz", type=int, default=1280)
    parser.add_argument("--mock", type=Path,
                        help="JSON de detecções simuladas (teste sem modelo)")
    parser.add_argument("--kb", type=Path, default=Path("kb/stride_kb.yaml"))
    parser.add_argument("--out", type=Path, default=Path("relatorio_stride.md"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.mock:
        detections = load_mock_detections(args.mock)
        source_name = args.mock.name
    elif args.image:
        detections = detect_components(args.image, args.weights,
                                       args.conf, args.imgsz)
        source_name = args.image.name
    else:
        parser.error("informe --image ou --mock")

    logger.info("%d componentes detectados", len(detections))

    engine = StrideEngine(ThreatIndex(args.kb))
    analysis = engine.analyze(detections)
    severity_facets = dict(analysis["facets"]["por_severidade_residual"])
    logger.info("%d ameaças mapeadas %s", len(analysis["findings"]),
                severity_facets)

    report = engine.report_markdown(analysis, image_name=source_name)
    write_outputs(report, analysis, detections, args.out)
    logger.info("relatório salvo em %s (+ .json estruturado)", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
