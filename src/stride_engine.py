"""Motor de modelagem de ameaças STRIDE.

Transforma a lista de componentes detectados em uma análise estruturada:
consulta as ameaças de cada componente no índice, calcula a severidade
residual quando controles compensatórios estão presentes no diagrama e
produz o relatório final em Markdown.

Regra de risco residual: a presença de um componente mitigador (ex.: WAF,
serviço de identidade, auditoria) reduz em um nível a severidade das ameaças
das categorias que ele mitiga — exceto as ameaças do próprio controle, que
permanecem integrais. A redução é sempre registrada no relatório.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from .kb_search import ThreatIndex

SEVERITY_RANK = {"alta": 3, "media": 2, "baixa": 1}
SEVERITY_STEP_DOWN = {"alta": "media", "media": "baixa", "baixa": "baixa"}
STRIDE_CATEGORIES = (
    "Spoofing",
    "Tampering",
    "Repudiation",
    "Information Disclosure",
    "Denial of Service",
    "Elevation of Privilege",
)


class StrideEngine:
    def __init__(self, index: ThreatIndex):
        self._index = index

    # ------------------------------------------------------------------
    # Análise
    # ------------------------------------------------------------------

    def analyze(self, detections: list[dict[str, Any]]) -> dict[str, Any]:
        """Produz a análise STRIDE a partir das detecções do modelo.

        ``detections`` é a saída do detector: uma lista de dicionários com ao
        menos a chave ``class`` (classe funcional do componente).
        """
        component_counts = Counter(det["class"] for det in detections)
        mitigators = self._active_mitigators(component_counts)

        findings = []
        for component in sorted(component_counts):
            for threat in self._index.threats_for(component):
                findings.append(self._build_finding(
                    threat, component, component_counts[component], mitigators))

        findings.sort(key=lambda f: (-SEVERITY_RANK[f["residual"]],
                                     STRIDE_CATEGORIES.index(f["category"])))
        return {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "components": dict(component_counts),
            "mitigated_categories": mitigators,
            "findings": findings,
            "facets": {
                "por_categoria": Counter(f["category"] for f in findings),
                "por_severidade_residual": Counter(f["residual"] for f in findings),
            },
        }

    def _active_mitigators(self,
                           component_counts: Counter) -> dict[str, list[str]]:
        """Mapeia categoria STRIDE -> controles presentes que a mitigam."""
        mitigators: dict[str, list[str]] = {}
        for component in component_counts:
            meta = self._index.metadata.get(component, {})
            if not meta.get("is_mitigation"):
                continue
            for category in meta.get("mitigates", []):
                mitigators.setdefault(category, []).append(meta["display"])
        return mitigators

    def _build_finding(self, threat: dict[str, Any], component: str,
                       instances: int,
                       mitigators: dict[str, list[str]]) -> dict[str, Any]:
        residual = threat["severity"]
        mitigation_note = None
        component_is_control = self._index.metadata[component].get("is_mitigation")
        active = mitigators.get(threat["category"])
        if active and not component_is_control:
            residual = SEVERITY_STEP_DOWN[threat["severity"]]
            controls = ", ".join(sorted(set(active)))
            mitigation_note = ("Risco residual reduzido: controle compensatório "
                               f"presente no diagrama ({controls}).")
        return {**threat, "instances": instances,
                "residual": residual, "mitigation_note": mitigation_note}

    # ------------------------------------------------------------------
    # Relatório
    # ------------------------------------------------------------------

    def report_markdown(self, analysis: dict[str, Any],
                        image_name: str = "") -> str:
        sections = [
            self._section_header(analysis, image_name),
            self._section_components(analysis),
            self._section_controls(analysis),
            self._section_findings(analysis),
            self._section_summary(analysis),
        ]
        return "\n".join(part for part in sections if part)

    def _section_header(self, analysis: dict[str, Any],
                        image_name: str) -> str:
        source = f" — diagrama analisado: `{image_name}`" if image_name else ""
        return ("# Relatório de Modelagem de Ameaças — STRIDE\n\n"
                f"*Gerado automaticamente em {analysis['generated_at']}{source}*\n")

    def _section_components(self, analysis: dict[str, Any]) -> str:
        lines = ["## 1. Componentes identificados no diagrama\n",
                 "| Componente | Instâncias |", "|---|---|"]
        for component, count in sorted(analysis["components"].items()):
            display = self._index.metadata.get(component, {}).get(
                "display", component)
            lines.append(f"| {display} (`{component}`) | {count} |")
        lines.append("")
        return "\n".join(lines)

    def _section_controls(self, analysis: dict[str, Any]) -> str:
        mitigated = analysis["mitigated_categories"]
        if not mitigated:
            return ""
        lines = ["## 2. Controles compensatórios detectados\n"]
        for category, controls in sorted(mitigated.items()):
            names = ", ".join(sorted(set(controls)))
            lines.append(f"- **{category}** parcialmente mitigado por: {names}")
        lines.append("")
        return "\n".join(lines)

    def _section_findings(self, analysis: dict[str, Any]) -> str:
        lines = ["## 3. Ameaças por categoria STRIDE\n"]
        for category in STRIDE_CATEGORIES:
            group = [f for f in analysis["findings"]
                     if f["category"] == category]
            if not group:
                continue
            lines.append(f"### {category}\n")
            for finding in group:
                lines.extend(self._format_finding(finding))
        return "\n".join(lines)

    @staticmethod
    def _format_finding(finding: dict[str, Any]) -> list[str]:
        instances = (f" ×{finding['instances']}"
                     if finding["instances"] > 1 else "")
        severity = f"Severidade: {finding['severity']}"
        if finding["residual"] != finding["severity"]:
            severity += f" → residual: **{finding['residual']}**"
        else:
            severity += f" (residual: {finding['residual']})"
        if finding["cwe"]:
            severity += f" | CWE: {finding['cwe']}"

        lines = [f"**{finding['title']}** — "
                 f"{finding['component_display']}{instances}  ",
                 severity, f"\n{finding['description']}\n"]
        if finding["mitigation_note"]:
            lines.append(f"> {finding['mitigation_note']}\n")
        lines.append("Contramedidas recomendadas:")
        lines.extend(f"- {measure}"
                     for measure in finding["countermeasures"].split(" | "))
        lines.append("")
        return lines

    def _section_summary(self, analysis: dict[str, Any]) -> str:
        facets = analysis["facets"]
        lines = ["## 4. Sumário executivo\n",
                 "| Severidade residual | Qtde |", "|---|---|"]
        for severity in ("alta", "media", "baixa"):
            count = facets["por_severidade_residual"].get(severity, 0)
            lines.append(f"| {severity} | {count} |")
        lines.append("")
        lines.extend(["| Categoria STRIDE | Qtde |", "|---|---|"])
        for category in STRIDE_CATEGORIES:
            lines.append(f"| {category} | "
                         f"{facets['por_categoria'].get(category, 0)} |")
        lines.append("")

        total = len(analysis["findings"])
        high = facets["por_severidade_residual"].get("alta", 0)
        lines.append(
            f"Foram identificadas **{total} ameaças** potenciais, das quais "
            f"**{high} de severidade residual alta**. Recomenda-se priorizar "
            "as contramedidas das ameaças de severidade alta antes do deploy "
            "em produção.")
        return "\n".join(lines)
