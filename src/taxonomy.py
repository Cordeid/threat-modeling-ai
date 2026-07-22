"""Taxonomia de componentes de arquitetura.

Fonte única de verdade para as classes do detector. A ordem define os ids
YOLO e não deve ser alterada após o treino de um modelo.
"""

CLASSES: tuple[str, ...] = (
    "user",
    "internet_gateway",
    "waf_shield",
    "load_balancer",
    "api_gateway",
    "compute",
    "serverless",
    "database",
    "cache",
    "storage",
    "queue_messaging",
    "auth_identity",
    "monitoring",
    "external_service",
)

CLASS_ID: dict[str, int] = {name: idx for idx, name in enumerate(CLASSES)}
