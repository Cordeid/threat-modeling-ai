"""Interface de demonstração: upload do diagrama e relatório STRIDE."""

import tempfile
from pathlib import Path

import streamlit as st

from analyze import detect_components
from src.kb_search import ThreatIndex
from src.stride_engine import StrideEngine

DEFAULT_WEIGHTS = "runs/detect/threat_detector/weights/best.pt"

st.set_page_config(page_title="Modelagem de Ameaças com IA", layout="wide")
st.title("Modelagem de Ameaças STRIDE com IA")
st.caption("Detecção supervisionada de componentes de arquitetura "
           "e geração automática do relatório de ameaças")

weights = st.sidebar.text_input("Pesos do modelo", DEFAULT_WEIGHTS)
confidence = st.sidebar.slider("Confiança mínima", 0.10, 0.90, 0.35, 0.05)
uploaded = st.file_uploader("Diagrama de arquitetura (PNG/JPG)",
                            type=["png", "jpg", "jpeg"])

if uploaded:
    temp_path = Path(tempfile.mkstemp(suffix=Path(uploaded.name).suffix)[1])
    temp_path.write_bytes(uploaded.getvalue())

    left, right = st.columns(2)
    left.image(str(temp_path), caption="Diagrama enviado",
               use_container_width=True)

    with st.spinner("Detectando componentes..."):
        detections = detect_components(temp_path, Path(weights),
                                       confidence, 1280)

    right.subheader(f"{len(detections)} componentes detectados")
    right.json(detections, expanded=False)

    engine = StrideEngine(ThreatIndex("kb/stride_kb.yaml"))
    analysis = engine.analyze(detections)
    report = engine.report_markdown(analysis, image_name=uploaded.name)

    st.markdown(report)
    st.download_button("Baixar relatório (.md)", report,
                       file_name="relatorio_stride.md")
