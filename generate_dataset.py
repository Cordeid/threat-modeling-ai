"""Gerador de dataset sintético com anotação automática.

Renderiza diagramas de arquitetura em nuvem (iconografia oficial AWS e Azure)
com a biblioteca ``diagrams``/Graphviz e produz as anotações YOLO sem
intervenção manual: a mesma fonte DOT é renderizada em PNG (imagem de treino)
e em JSON (posições dos nós), e as coordenadas do Graphviz são convertidas em
bounding boxes normalizadas.

Fundamentação da abordagem: docs/adr/002-dataset-sintetico.md

Uso:
    python generate_dataset.py --n 2000 --out dataset --preview 10
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import random
import subprocess
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from diagrams import Cluster, Diagram, Edge

from diagrams.aws.compute import EC2, ECS, AutoScaling, Lambda
from diagrams.aws.database import Aurora, Dynamodb, ElastiCache, RDS
from diagrams.aws.engagement import SES
from diagrams.aws.general import InternetAlt1, InternetAlt2, Marketplace, SslPadlock, Toolkit
from diagrams.aws.integration import SNS, SQS
from diagrams.aws.management import Cloudtrail, Cloudwatch
from diagrams.aws.network import ALB, ELB, NLB, APIGateway, CloudFront, InternetGateway
from diagrams.aws.security import IAM, KMS, WAF, Cognito, Shield
from diagrams.aws.storage import EFS, S3, Backup

from diagrams.azure.compute import VM, AppServices, ContainerInstances, FunctionApps
from diagrams.azure.database import CacheForRedis, CosmosDb, SQLDatabases
from diagrams.azure.devops import ApplicationInsights
from diagrams.azure.general import Cubes, Toolbox
from diagrams.azure.general import Marketplace as AzureMarketplace
from diagrams.azure.identity import ActiveDirectory, ManagedIdentities
from diagrams.azure.integration import APIManagement, AzureServiceBus, EventGridTopics, LogicApps
from diagrams.azure.network import ApplicationGateway, CDNProfiles, Firewall, FrontDoors, LoadBalancers
from diagrams.azure.security import KeyVaults, Sentinel
from diagrams.azure.storage import BlobStorage, StorageAccounts
from diagrams.azure.web import AppServices as WebAppServices

from diagrams.generic.device import Mobile, Tablet
from diagrams.generic.network import Router, Subnet, Switch, VPN
from diagrams.onprem.client import Client, User, Users
from diagrams.saas.identity import Auth0

from src.taxonomy import CLASSES, CLASS_ID

logger = logging.getLogger(__name__)

POINTS_PER_INCH = 72.0

# Ícones inseridos como distratores: nós Graphviz reais, porém nunca passados
# por ``NodeRegistry.add``, portanto ausentes do JSON de layout anotado e sem
# bounding box. Objetivo: o modelo aprender a ignorar cadeados de segurança,
# marcas d'água de provedor e ícones genéricos de rede/topologia.
DISTRACTOR_LOGOS = {
    "aws": (Marketplace, InternetAlt1, InternetAlt2, Toolkit),
    "azure": (AzureMarketplace, Cubes, Toolbox),
}
GENERIC_NETWORK_ICONS = (Router, Switch, Subnet, VPN)

LOOSE_LABELS = (
    "v1.2", "DRAFT", "Prod", "us-east-1", "brazilsouth", "Rev. 3",
    "Confidencial", "Internal Use Only", "Region A", "2024",
)

# Toggles de ablação (sessão 3, diagnóstico da regressão em arquitetura2):
# permitem isolar a contribuição de cada mudança sem duplicar templates.
# Controlados via --no-deep-nesting / --no-distractors em main().
DEEP_NESTING = True
DISTRACTORS_ENABLED = True

# Pools por provedor: classe funcional -> [(construtor de ícone, rótulos)].
# Os rótulos reproduzem a nomenclatura encontrada em diagramas reais.
ICON_POOLS = {
    "aws": {
        "user": [(Users, ["Usuários", "Users", "Usuários SEI", "Clientes"]),
                 (User, ["Admin", "Operador"]),
                 (Mobile, ["App Mobile"]), (Client, ["Client"])],
        "internet_gateway": [(CloudFront, ["Amazon CloudFront", "CDN"]),
                             (InternetGateway, ["Internet Gateway"])],
        "waf_shield": [(WAF, ["AWS WAF"]), (Shield, ["AWS Shield"])],
        "load_balancer": [(ALB, ["Application Load Balancer", "ALB"]),
                          (ELB, ["Elastic Load Balancer"]), (NLB, ["NLB"])],
        "api_gateway": [(APIGateway, ["Amazon API Gateway", "API Gateway"])],
        "compute": [(EC2, ["EC2", "API Server", "SEI / SIP", "App Server", "Web Server"]),
                    (ECS, ["Amazon ECS", "Containers"]),
                    (AutoScaling, ["Auto Scaling"])],
        "serverless": [(Lambda, ["AWS Lambda", "Função Lambda"])],
        "database": [(RDS, ["Amazon RDS (Primary)", "Amazon RDS (Secondary)", "RDS MySQL"]),
                     (Aurora, ["Amazon Aurora"]), (Dynamodb, ["DynamoDB"])],
        "cache": [(ElastiCache, ["Amazon ElastiCache", "ElastiCache (memcached)", "Redis"])],
        "storage": [(S3, ["Amazon S3", "S3 Bucket"]),
                    (EFS, ["Amazon EFS", "EFS Multi-AZ"]), (Backup, ["AWS Backup"])],
        "queue_messaging": [(SQS, ["Amazon SQS", "Fila SQS"]), (SNS, ["Amazon SNS"]),
                            (SES, ["Amazon SES", "Simple Email Service"])],
        "auth_identity": [(IAM, ["AWS IAM"]), (KMS, ["AWS KMS", "Key Management Service"]),
                          (Cognito, ["Amazon Cognito"])],
        "monitoring": [(Cloudwatch, ["Amazon CloudWatch"]), (Cloudtrail, ["AWS CloudTrail"])],
        "external_service": [(Auth0, ["SaaS Auth"]), (Tablet, ["Sistema Externo"])],
    },
    "azure": {
        "user": [(Users, ["Usuários", "Developers"]), (User, ["Consumer"]),
                 (Client, ["Browser"]), (Mobile, ["Mobile App"])],
        "internet_gateway": [(CDNProfiles, ["Azure CDN"]), (FrontDoors, ["Front Door"])],
        "waf_shield": [(Firewall, ["Azure Firewall", "WAF"])],
        "load_balancer": [(LoadBalancers, ["Azure Load Balancer"]),
                          (ApplicationGateway, ["Application Gateway"])],
        "api_gateway": [(APIManagement, ["API Management", "API gateway"])],
        "compute": [(VM, ["Virtual Machine", "VM Scale Set"]),
                    (AppServices, ["App Service", "Developer portal"]),
                    (LogicApps, ["Logic Apps", "Workflow"]),
                    (ContainerInstances, ["Container Instances"])],
        "serverless": [(FunctionApps, ["Azure Functions"])],
        "database": [(SQLDatabases, ["Azure SQL Database"]), (CosmosDb, ["Cosmos DB"])],
        "cache": [(CacheForRedis, ["Azure Cache for Redis"])],
        "storage": [(BlobStorage, ["Blob Storage"]), (StorageAccounts, ["Storage Account"])],
        "queue_messaging": [(AzureServiceBus, ["Service Bus"]), (EventGridTopics, ["Event Grid"])],
        "auth_identity": [(ActiveDirectory, ["Microsoft Entra", "Entra ID"]),
                          (KeyVaults, ["Key Vault"]), (ManagedIdentities, ["Managed Identity"])],
        "monitoring": [(ApplicationInsights, ["App Insights"]), (Sentinel, ["Sentinel"])],
        "external_service": [(WebAppServices, ["Azure services"]), (Auth0, ["SaaS services"]),
                             (Tablet, ["REST / SOAP"])],
    },
}


@dataclass(frozen=True)
class BoundingBox:
    class_name: str
    x0: float
    y0: float
    x1: float
    y1: float

    def to_yolo(self, width: int, height: int) -> str:
        cx = (self.x0 + self.x1) / 2 / width
        cy = (self.y0 + self.y1) / 2 / height
        w = (self.x1 - self.x0) / width
        h = (self.y1 - self.y0) / height
        return f"{CLASS_ID[self.class_name]} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"


class NodeRegistry:
    """Associa o id interno de cada nó Graphviz à sua classe funcional."""

    def __init__(self) -> None:
        self._by_node_id: dict[str, str] = {}

    def add(self, provider: str, class_name: str):
        constructor, labels = random.choice(ICON_POOLS[provider][class_name])
        node = constructor(random.choice(labels))
        self._by_node_id[node._id] = class_name
        return node

    def class_of(self, node_id: str) -> str | None:
        return self._by_node_id.get(node_id)


def _connect(source, target, dashed: bool = False):
    if dashed:
        source >> Edge(style="dashed", color="#666666") >> target
    else:
        source >> target
    return target


def scatter_locks(count: int = 1) -> None:
    """Insere cadeados de segurança sem anotação, tipicamente em borda de subnet."""
    if not DISTRACTORS_ENABLED:
        return
    for _ in range(count):
        SslPadlock("")


def scatter_floating_distractors(provider: str) -> None:
    """Insere logos de provedor e ícones genéricos de rede soltos no canvas."""
    if not DISTRACTORS_ENABLED:
        return
    for _ in range(random.randint(1, 3)):
        if random.random() < 0.5:
            constructor = random.choice(DISTRACTOR_LOGOS[provider])
        else:
            constructor = random.choice(GENERIC_NETWORK_ICONS)
        constructor("")


def draw_loose_elements(image: Image.Image) -> Image.Image:
    """Desenha labels soltos e setas decorativas via PIL, sem contrapartida anotada."""
    if not DISTRACTORS_ENABLED:
        return image
    canvas = image.copy()
    draw = ImageDraw.Draw(canvas)
    width, height = canvas.size

    for _ in range(random.randint(0, 2)):
        text = random.choice(LOOSE_LABELS)
        position = (random.randint(10, max(10, width - 100)),
                   random.randint(10, max(10, height - 30)))
        draw.text(position, text, fill=random.choice(("#888888", "#aaaaaa", "#666666")))

    for _ in range(random.randint(0, 2)):
        x0, y0 = random.randint(0, width), random.randint(0, height)
        x1 = x0 + random.randint(-150, 150)
        y1 = y0 + random.randint(-150, 150)
        draw.line([(x0, y0), (x1, y1)], fill="#999999", width=2)
        draw.polygon([(x1, y1), (x1 - 6, y1 - 3), (x1 - 6, y1 + 3)], fill="#999999")

    return canvas


def degrade_image(image: Image.Image) -> Image.Image:
    """Simula artefatos de captura de tela de PDF: compressão JPEG, reamostragem e ruído.

    As imagens de avaliação do hackathon são screenshots, não renders limpos;
    sem essa degradação o gerador sintético tem gap de domínio contra elas.
    """
    work = image.convert("RGB")

    buffer = io.BytesIO()
    work.save(buffer, format="JPEG", quality=random.randint(50, 80))
    buffer.seek(0)
    work = Image.open(buffer).convert("RGB")

    if random.random() < 0.6:
        scale = random.uniform(0.5, 0.8)
        small_size = (max(1, int(work.width * scale)), max(1, int(work.height * scale)))
        work = work.resize(small_size, Image.BILINEAR).resize(image.size, Image.BILINEAR)

    if random.random() < 0.5:
        noise = np.random.normal(0, random.uniform(3, 10), (work.height, work.width, 3))
        noisy = np.asarray(work).astype(np.float32) + noise
        work = Image.fromarray(np.clip(noisy, 0, 255).astype(np.uint8))

    return work


# ---------------------------------------------------------------------------
# Templates de arquitetura.
# Cada função monta um padrão realista com variação aleatória de composição.
# ---------------------------------------------------------------------------

def template_web_three_tier(provider: str, registry: NodeRegistry) -> None:
    entry = registry.add(provider, "user")
    if random.random() < 0.7:
        entry = _connect(entry, registry.add(provider, "internet_gateway"))
    if random.random() < 0.6:
        entry = _connect(entry, registry.add(provider, "waf_shield"))

    outer = Cluster(random.choice(["AWS Account", "Azure Subscription", "Cloud"])) \
        if DEEP_NESTING else nullcontext()
    with outer:
        with Cluster(random.choice(["VPC", "Virtual Network", "Production"])):
            balancer = _connect(entry, registry.add(provider, "load_balancer"))
            with Cluster(random.choice(["Private Subnet", "App Tier"])):
                servers = [registry.add(provider, "compute")
                           for _ in range(random.randint(1, 3))]
                if random.random() < 0.6:
                    scatter_locks(random.randint(1, 2))
            data_stores = [registry.add(provider, "database")]
            if random.random() < 0.6:
                data_stores.append(registry.add(provider, "cache"))
            if random.random() < 0.5:
                data_stores.append(registry.add(provider, "storage"))
            for server in servers:
                balancer >> server
                for store in data_stores:
                    server >> store

    if random.random() < 0.5:
        servers[0] >> registry.add(provider, "monitoring")


def template_serverless_api(provider: str, registry: NodeRegistry) -> None:
    gateway = _connect(registry.add(provider, "user"),
                       registry.add(provider, "api_gateway"))
    gateway >> registry.add(provider, "auth_identity")

    functions = [registry.add(provider, "serverless")
                 for _ in range(random.randint(1, 3))]
    database = registry.add(provider, "database")
    queue = registry.add(provider, "queue_messaging") if random.random() < 0.7 else None
    storage = registry.add(provider, "storage") if random.random() < 0.5 else None
    for fn in functions:
        gateway >> fn
        fn >> database
        if queue:
            fn >> queue
        if storage:
            fn >> storage


def template_multi_az(provider: str, registry: NodeRegistry) -> None:
    """Layout denso multi-AZ com coluna de governança (padrão da Figura 1)."""
    entry = registry.add(provider, "user")
    for edge_class in ("waf_shield", "internet_gateway", "waf_shield"):
        if random.random() < 0.8:
            entry = _connect(entry, registry.add(provider, edge_class))

    zones = []
    with Cluster(random.choice(["AWS Cloud", "Azure Cloud", "Cloud"])):
        with Cluster("VPC"):
            for zone_index in range(random.randint(2, 3)):
                with Cluster(f"Availability Zone {chr(65 + zone_index)}"):
                    subnet = Cluster(random.choice(["Subnet", "Private Subnet"])) \
                        if DEEP_NESTING else nullcontext()
                    with subnet:
                        balancer = registry.add(provider, "load_balancer")
                        server = registry.add(provider, "compute")
                        balancer >> server
                        if random.random() < 0.7:
                            scatter_locks(1)
                    zones.append((balancer, server))
            with Cluster("Data"):
                stores = [registry.add(provider, "database")
                          for _ in range(random.randint(1, 2))]
                if random.random() < 0.8:
                    stores.append(registry.add(provider, "cache"))
                if random.random() < 0.7:
                    stores.append(registry.add(provider, "storage"))
            for _, server in zones:
                for store in stores:
                    server >> store
        with Cluster("Governance"):
            compliance = Cluster("Compliance") if DEEP_NESTING else nullcontext()
            with compliance:
                for side_class in ("monitoring", "monitoring", "auth_identity"):
                    if random.random() < 0.75:
                        registry.add(provider, side_class)
            for side_class in ("queue_messaging", "storage"):
                if random.random() < 0.75:
                    registry.add(provider, side_class)

    entry >> zones[0][0]


def template_api_management(provider: str, registry: NodeRegistry) -> None:
    """Layout esparso horizontal de gestão de APIs (padrão da Figura 2)."""
    consumer = registry.add(provider, "user")
    identity = registry.add(provider, "auth_identity")
    outer = Cluster(random.choice(["Azure Subscription", "AWS Account", "Platform"])) \
        if DEEP_NESTING else nullcontext()
    with outer:
        with Cluster("Resource group"):
            gateway = registry.add(provider, "api_gateway")
            workflow = registry.add(provider, "compute")
            portal = registry.add(provider, "compute") if random.random() < 0.7 else None
        with Cluster("Backend Systems"):
            backends = []
            partner = Cluster("Partner APIs") if DEEP_NESTING else nullcontext()
            with partner:
                backends += [registry.add(provider, "external_service")
                            for _ in range(random.randint(1, 2))]
            if DEEP_NESTING and random.random() < 0.6:
                with Cluster("Internal Services"):
                    backends += [registry.add(provider, "external_service")
                                for _ in range(random.randint(1, 2))]
            elif not DEEP_NESTING:
                backends += [registry.add(provider, "external_service")
                            for _ in range(random.randint(1, 2))]

    _connect(consumer, gateway, dashed=random.random() < 0.4)
    consumer >> identity
    gateway >> workflow
    if portal:
        _connect(portal, gateway, dashed=True)
    for backend in backends:
        workflow >> backend


def template_event_pipeline(provider: str, registry: NodeRegistry) -> None:
    entry = registry.add(provider, "user")
    if random.random() < 0.5:
        entry = _connect(entry, registry.add(provider, "api_gateway"))
    queue = _connect(entry, registry.add(provider, "queue_messaging"))

    worker_class = "serverless" if random.random() < 0.5 else "compute"
    workers = [registry.add(provider, worker_class)
               for _ in range(random.randint(1, 2))]
    database = registry.add(provider, "database")
    storage = registry.add(provider, "storage")
    monitor = registry.add(provider, "monitoring") if random.random() < 0.6 else None
    for worker in workers:
        queue >> worker
        worker >> database
        worker >> storage
        if monitor:
            worker >> monitor


TEMPLATES = (
    template_web_three_tier,
    template_serverless_api,
    template_multi_az,
    template_api_management,
    template_event_pipeline,
)


# ---------------------------------------------------------------------------
# Renderização e extração de anotações
# ---------------------------------------------------------------------------

def extract_bounding_boxes(dot_source: str, image: Image.Image,
                           registry: NodeRegistry) -> list[BoundingBox]:
    """Converte posições do layout Graphviz em bounding boxes na imagem.

    O JSON do Graphviz descreve o grafo em pontos tipográficos com origem no
    canto inferior esquerdo e sem a margem (``pad``) aplicada no PNG. A escala
    é derivada das dimensões reais da imagem, o que torna a conversão
    independente do DPI de renderização.
    """
    # No Windows, os caminhos de ícone da lib `diagrams` misturam "\" com "/";
    # o `dot -Tjson` corrompe o draw op de imagem quando há "\" no atributo
    # `image`, gerando JSON inválido. A troca por "/" não afeta o PNG (esse
    # renderer já aceita ambos os separadores).
    sanitized_source = dot_source.replace("\\", "/")
    layout = json.loads(subprocess.run(
        ["dot", "-Tjson"], input=sanitized_source,
        capture_output=True, text=True, check=True).stdout)

    width, height = image.size
    x_min, y_min, x_max, y_max = (float(v) for v in layout["bb"].split(","))
    pad_points = float(layout.get("pad", "0")) * POINTS_PER_INCH
    scale_x = width / (x_max - x_min + 2 * pad_points)
    scale_y = height / (y_max - y_min + 2 * pad_points)

    boxes: list[BoundingBox] = []
    for node in layout.get("objects", []):
        class_name = registry.class_of(node.get("name", ""))
        if class_name is None or "pos" not in node:
            continue
        center_x, center_y = (float(v) for v in node["pos"].split(","))
        half_w = float(node["width"]) * POINTS_PER_INCH / 2
        half_h = float(node["height"]) * POINTS_PER_INCH / 2
        boxes.append(BoundingBox(
            class_name=class_name,
            x0=max(0.0, (center_x - half_w - x_min + pad_points) * scale_x),
            x1=min(float(width), (center_x + half_w - x_min + pad_points) * scale_x),
            y0=max(0.0, height - (center_y + half_h - y_min + pad_points) * scale_y),
            y1=min(float(height), height - (center_y - half_h - y_min + pad_points) * scale_y),
        ))
    return boxes


def flatten_to_white(image_path: Path) -> Image.Image:
    """Achata transparência sobre fundo branco para entrada consistente."""
    image = Image.open(image_path)
    if image.mode not in ("RGBA", "P"):
        return image
    background = Image.new("RGB", image.size, "white")
    rgba = image.convert("RGBA")
    background.paste(rgba, mask=rgba.split()[-1])
    background.save(image_path)
    return background


def save_preview(image: Image.Image, boxes: list[BoundingBox],
                 destination: Path) -> None:
    preview = image.copy()
    draw = ImageDraw.Draw(preview)
    for box in boxes:
        draw.rectangle([box.x0, box.y0, box.x1, box.y1], outline="red", width=3)
        draw.text((box.x0, max(0, box.y0 - 14)), box.class_name, fill="red")
    preview.save(destination)


def render_sample(index: int, images_dir: Path, labels_dir: Path,
                  preview_dir: Path | None, degrade: bool) -> str:
    provider = random.choice(("aws", "azure"))
    template = random.choice(TEMPLATES)
    direction = "LR" if template is template_api_management \
        else random.choice(("TB", "LR", "TB"))
    registry = NodeRegistry()
    stem = f"synt_{index:05d}"

    graph_attr = {
        "nodesep": f"{random.uniform(0.3, 0.9):.2f}",
        "ranksep": f"{random.uniform(0.4, 1.0):.2f}",
        "bgcolor": random.choice(("white", "white", "transparent")),
    }
    with Diagram("", filename=str(images_dir / stem), show=False,
                 direction=direction, outformat="png",
                 graph_attr=graph_attr) as diagram:
        template(provider, registry)
        scatter_floating_distractors(provider)
        dot_source = diagram.dot.source

    image_path = images_dir / f"{stem}.png"
    image = flatten_to_white(image_path)
    boxes = extract_bounding_boxes(dot_source, image, registry)

    image = draw_loose_elements(image)
    if degrade and random.random() < 0.4:
        image = degrade_image(image)
    image.save(image_path)

    width, height = image.size
    label_lines = [box.to_yolo(width, height) for box in boxes]
    (labels_dir / f"{stem}.txt").write_text("\n".join(label_lines))

    if preview_dir is not None:
        save_preview(image, boxes, preview_dir / f"{stem}_preview.png")

    return template.__name__


def write_dataset_config(root: Path) -> None:
    # Caminho absoluto: "path: ." só resolve corretamente se o treino for
    # executado com cwd = root; train.py roda a partir da raiz do projeto.
    names = "\n".join(f"  {idx}: {name}" for idx, name in enumerate(CLASSES))
    (root / "data.yaml").write_text(
        f"path: {root.resolve().as_posix()}\ntrain: images/train\n"
        f"val: images/val\nnames:\n{names}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera diagramas sintéticos de arquitetura com anotações YOLO.")
    parser.add_argument("--n", type=int, default=50,
                        help="quantidade de imagens a gerar")
    parser.add_argument("--out", type=Path, default=Path("dataset"),
                        help="diretório de saída do dataset")
    parser.add_argument("--preview", type=int, default=0,
                        help="salva N imagens de auditoria com boxes desenhados")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--degrade", action="store_true",
                        help="aplica artefatos de screenshot (JPEG/ruído) em ~40%% das imagens")
    parser.add_argument("--no-deep-nesting", action="store_true",
                        help="ablação: reverte templates ao nível de aninhamento da v0")
    parser.add_argument("--no-distractors", action="store_true",
                        help="ablação: desativa cadeados/logos/labels/setas sem anotação")
    args = parser.parse_args()

    global DEEP_NESTING, DISTRACTORS_ENABLED
    DEEP_NESTING = not args.no_deep_nesting
    DISTRACTORS_ENABLED = not args.no_distractors

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    random.seed(args.seed)

    images_dir = args.out / "images" / "train"
    labels_dir = args.out / "labels" / "train"
    preview_dir = args.out / "previews" if args.preview else None
    for directory in (images_dir, labels_dir, preview_dir):
        if directory is not None:
            directory.mkdir(parents=True, exist_ok=True)

    template_counts: dict[str, int] = {}
    for index in range(args.n):
        use_preview = preview_dir if index < args.preview else None
        template_name = render_sample(index, images_dir, labels_dir,
                                      use_preview, args.degrade)
        template_counts[template_name] = template_counts.get(template_name, 0) + 1
        if (index + 1) % 100 == 0:
            logger.info("%d/%d imagens geradas", index + 1, args.n)

    write_dataset_config(args.out)
    logger.info("concluído: %s", template_counts)


if __name__ == "__main__":
    main()
