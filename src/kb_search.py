"""Índice de busca de vulnerabilidades e contramedidas.

Carrega a base de conhecimento STRIDE (``kb/stride_kb.yaml``) em um índice
full-text local (SQLite FTS5) com consultas por texto livre, filtros por
campo e agregações por faceta.

Fundamentação do design: docs/adr/004-indice-local-de-vulnerabilidades.md
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import yaml

_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS threats USING fts5(
    component,
    component_display,
    category,
    title,
    description,
    severity,
    cwe,
    countermeasures
);
"""

_COLUMNS = ("component", "component_display", "category", "title",
            "description", "severity", "cwe", "countermeasures")

_FACET_FIELDS = frozenset({"category", "severity", "component"})


class ComponentMetadata(dict):
    """Metadados por componente: nome de exibição e papel mitigador."""


class ThreatIndex:
    """Índice consultável de ameaças STRIDE por componente de arquitetura."""

    def __init__(self, kb_path: str | Path, db_path: str | Path = ":memory:"):
        self._conn = sqlite3.connect(str(db_path))
        self._conn.executescript(_SCHEMA)
        self.metadata: dict[str, ComponentMetadata] = {}
        self._load_knowledge_base(Path(kb_path))

    def _load_knowledge_base(self, kb_path: Path) -> None:
        knowledge_base = yaml.safe_load(kb_path.read_text(encoding="utf-8"))
        rows = []
        for component, entry in knowledge_base.items():
            self.metadata[component] = ComponentMetadata(
                display=entry.get("display", component),
                is_mitigation=entry.get("is_mitigation", False),
                mitigates=entry.get("mitigates", []),
            )
            for threat in entry.get("threats", []):
                rows.append((
                    component,
                    entry.get("display", component),
                    threat["category"],
                    threat["title"],
                    threat["description"],
                    threat["severity"],
                    ", ".join(threat.get("cwe", [])),
                    " | ".join(threat["countermeasures"]),
                ))
        self._conn.executemany(
            f"INSERT INTO threats VALUES ({','.join('?' * len(_COLUMNS))})", rows)
        self._conn.commit()

    def search(self, text: str | None = None, component: str | None = None,
               category: str | None = None,
               severity: str | None = None) -> list[dict[str, Any]]:
        """Consulta ameaças combinando texto livre e filtros exatos."""
        conditions, params = [], []
        if text:
            conditions.append("threats MATCH ?")
            params.append(text)
        for field, value in (("component", component),
                             ("category", category),
                             ("severity", severity)):
            if value:
                conditions.append(f"{field} = ?")
                params.append(value)

        sql = "SELECT * FROM threats"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        return [dict(zip(_COLUMNS, row))
                for row in self._conn.execute(sql, params)]

    def facets(self, field: str = "category") -> dict[str, int]:
        """Contagem de ameaças agrupada por um campo facetável."""
        if field not in _FACET_FIELDS:
            raise ValueError(f"campo não facetável: {field!r}")
        return dict(self._conn.execute(
            f"SELECT {field}, COUNT(*) FROM threats GROUP BY {field}"))

    def threats_for(self, component: str) -> list[dict[str, Any]]:
        return self.search(component=component)
