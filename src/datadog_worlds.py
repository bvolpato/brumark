"""Seeded Datadog telemetry worlds for executable query benchmarks."""

from __future__ import annotations

import hashlib
import random
from collections import defaultdict
from copy import deepcopy
from typing import Any, Mapping


SERVICE_CATALOG = [
    "api-gateway",
    "auth-service",
    "billing-worker",
    "cart-service",
    "catalog-service",
    "checkout-service",
    "checkout-ui",
    "edge-proxy",
    "email-worker",
    "feed-service",
    "fraud-scorer",
    "fulfillment-worker",
    "inventory-service",
    "ledger-service",
    "notification-service",
    "order-service",
    "payment-service",
    "pricing-service",
    "profile-service",
    "recommendation-service",
    "report-generator",
    "review-service",
    "search-service",
    "session-service",
    "shipping-service",
    "web-storefront",
    "wishlist-service",
    "worker-indexer",
]
ARCHITECTURES = ["arm64", "x86_64"]
AWS_REGIONS = ["us-east-1", "us-west-2", "eu-west-1"]
AWS_INSTANCE_TYPES = [
    ("c7g.large", "arm64", 2),
    ("c7g.2xlarge", "arm64", 8),
    ("m7i.large", "x86_64", 2),
    ("m7i.4xlarge", "x86_64", 16),
]
AZURE_LOCATIONS = ["eastus", "westus2", "westeurope"]
AZURE_SIZES = ["Standard_D4s_v5", "Standard_D8s_v5", "Standard_E16s_v5"]
GCP_ZONES = ["us-central1-a", "us-central1-b", "europe-west1-b"]
GCP_MACHINE_TYPES = ["n2-standard-4", "n2-standard-8", "e2-medium", "c3-standard-8"]
K8S_CLUSTERS = ["prod-us1-a", "prod-us1-b", "prod-eu1-a"]
DATACENTERS = ["us1.prod.example", "us3.prod.example", "eu1.prod.example"]
INTEGRATIONS = ["envoy", "kubernetes", "postgres", "prometheus", "redis"]
ERROR_MESSAGES = [
    "context deadline exceeded",
    "database connection pool exhausted",
    "received 503 from upstream",
    "request timed out",
]
SPAN_RESOURCES = ["GET /health", "GET /items", "POST /checkout", "POST /search"]
HTTP_ENDPOINTS = ["/checkout", "/items", "/search"]


def _stable_seed(*parts: object) -> int:
    return int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:16], 16)


def _rng(seed: int, name: str) -> random.Random:
    return random.Random(_stable_seed(seed, name))


def _service_catalog(seed: int, count: int) -> list[str]:
    if count > len(SERVICE_CATALOG):
        raise ValueError(f"operations_v1 supports at most {len(SERVICE_CATALOG)} services")
    services = sorted(SERVICE_CATALOG)
    _rng(seed, "services").shuffle(services)
    return services[:count]


def _tag_owner(service: str, index: int) -> dict[str, str]:
    if index % 9 == 0:
        return {"team": f"team-{index % 5}"}
    if index % 13 == 0:
        return {"nodegroups.datadoghq.com/name": f"nodes-{index % 4}"}
    return {"service": service}


def _metric_point(
    metric_rows: dict[str, list[dict[str, Any]]],
    metric: str,
    timestamp: int,
    value: float,
    tags: Mapping[str, str],
) -> None:
    metric_rows[metric].append(
        {"timestamp": timestamp, "value": round(float(value), 6), "tags": dict(tags)}
    )


def _operations_v1(seed: int, scale: Mapping[str, Any]) -> dict[str, Any]:
    services = _service_catalog(seed, int(scale.get("services", 28)))
    metric_services = services[: int(scale.get("metric_services", 12))]
    resources_per_service = int(scale.get("resources_per_service", 8))
    pods_per_service = int(scale.get("pods_per_service", 7))
    logs_per_service = int(scale.get("logs_per_service", 16))
    spans_per_service = int(scale.get("spans_per_service", 20))
    hosts_per_service = int(scale.get("hosts_per_service", 3))
    points = int(scale.get("metric_points", 10))
    metric_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)

    tables: dict[str, dict[str, Any]] = {
        "aws.ec2_instance": {
            "columns": {
                "instance_id": "VARCHAR",
                "architecture": "VARCHAR",
                "state": "JSON",
                "region": "VARCHAR",
                "instance_type": "VARCHAR",
                "vcpu_count": "BIGINT",
                "tags": "JSON",
            },
            "rows": [],
        },
        "aws.ebs_volume": {
            "columns": {
                "volume_id": "VARCHAR",
                "tags": "JSON",
                "size": "BIGINT",
                "iops": "BIGINT",
                "throughput": "BIGINT",
                "region": "VARCHAR",
                "state": "VARCHAR",
            },
            "rows": [],
        },
        "k8s.pods": {
            "columns": {
                "pod_name": "VARCHAR",
                "cluster_name": "VARCHAR",
                "namespace": "VARCHAR",
                "tags": "JSON",
                "status_phase": "VARCHAR",
                "restart_count": "BIGINT",
                "node_name": "VARCHAR",
            },
            "rows": [],
        },
        "dd.datadog_agent_integrations": {
            "columns": {
                "type": "VARCHAR",
                "host": "VARCHAR",
                "service": "VARCHAR",
                "enabled": "BOOLEAN",
            },
            "rows": [],
        },
        "gcp.compute_instance": {
            "columns": {
                "project_id": "VARCHAR",
                "zone": "VARCHAR",
                "machine_type": "VARCHAR",
                "gcp_status": "VARCHAR",
                "labels": "JSON",
            },
            "rows": [],
        },
        "azure.virtual_machine_instance": {
            "columns": {
                "location": "VARCHAR",
                "instance_view": "VARCHAR",
                "vm_size": "VARCHAR",
                "resource_group": "VARCHAR",
                "tags": "JSON",
            },
            "rows": [],
        },
        "_world_dd_logs": {
            "columns": {
                "timestamp": "TIMESTAMP",
                "service": "VARCHAR",
                "status": "VARCHAR",
                "env": "VARCHAR",
                "source": "VARCHAR",
                "message": "VARCHAR",
                "host": "VARCHAR",
            },
            "rows": [],
        },
        "_world_dd_spans": {
            "columns": {
                "timestamp": "TIMESTAMP",
                "service": "VARCHAR",
                "@duration": "DECIMAL",
                "env": "VARCHAR",
                "resource_name": "VARCHAR",
                "status": "VARCHAR",
            },
            "rows": [],
        },
    }

    for service_index, service in enumerate(services):
        namespace = service.removesuffix("-service").removesuffix("-worker")
        for index in range(resources_per_service):
            region = AWS_REGIONS[(service_index + index) % len(AWS_REGIONS)]
            instance_type, architecture, vcpus = AWS_INSTANCE_TYPES[
                (service_index * 3 + index) % len(AWS_INSTANCE_TYPES)
            ]
            running = (service_index + index) % 5 != 0
            tables["aws.ec2_instance"]["rows"].append(
                {
                    "instance_id": f"i-{service_index:02d}{index:03d}",
                    "architecture": architecture,
                    "state": {"name": "running" if running else "stopped"},
                    "region": region,
                    "instance_type": instance_type,
                    "vcpu_count": vcpus,
                    "tags": _tag_owner(service, service_index + index),
                }
            )

        for index in range(max(3, resources_per_service - 2)):
            tables["aws.ebs_volume"]["rows"].append(
                {
                    "volume_id": f"vol-{service_index:02d}{index:03d}",
                    "tags": _tag_owner(service, service_index + index),
                    "size": 50 + 25 * ((service_index + index) % 16),
                    "iops": None if index % 4 == 0 else 1000 + 500 * (index % 6),
                    "throughput": None if index % 5 == 0 else 100 + 25 * (index % 5),
                    "region": AWS_REGIONS[(service_index + index) % len(AWS_REGIONS)],
                    "state": "available" if (service_index + index) % 4 == 0 else "in-use",
                }
            )

        for index in range(pods_per_service):
            phase = ["Running", "Running", "Running", "Pending", "Unknown"][
                (service_index * 2 + index) % 5
            ]
            restarts = (service_index * 3 + index * 2) % 11
            tables["k8s.pods"]["rows"].append(
                {
                    "pod_name": f"{service}-{index:02d}",
                    "cluster_name": K8S_CLUSTERS[(service_index + index) % len(K8S_CLUSTERS)],
                    "namespace": namespace,
                    "tags": _tag_owner(service, service_index + index),
                    "status_phase": phase,
                    "restart_count": restarts,
                    "node_name": f"node-{(service_index + index) % 9:02d}",
                }
            )

        for index in range(3):
            tables["dd.datadog_agent_integrations"]["rows"].append(
                {
                    "type": INTEGRATIONS[(service_index + index) % len(INTEGRATIONS)],
                    "host": f"{service}-host-{index}",
                    "service": service,
                    "enabled": index % 4 != 3,
                }
            )

        for index in range(max(3, resources_per_service - 3)):
            zone = GCP_ZONES[(service_index + index) % len(GCP_ZONES)]
            machine_type = GCP_MACHINE_TYPES[(service_index * 2 + index) % len(GCP_MACHINE_TYPES)]
            tables["gcp.compute_instance"]["rows"].append(
                {
                    "project_id": f"project-{service_index % 4}",
                    "zone": zone,
                    "machine_type": (
                        f"https://www.googleapis.com/compute/v1/projects/prod/zones/{zone}"
                        f"/machineTypes/{machine_type}"
                    ),
                    "gcp_status": "RUNNING" if (service_index + index) % 4 != 0 else "TERMINATED",
                    "labels": {"service": service, "env": "prod"},
                }
            )

        for index in range(max(3, resources_per_service - 3)):
            power_state = ["running", "running", "stopped", "deallocated", "unknown"][
                (service_index + index) % 5
            ]
            tables["azure.virtual_machine_instance"]["rows"].append(
                {
                    "location": AZURE_LOCATIONS[(service_index + index) % len(AZURE_LOCATIONS)],
                    "instance_view": f"PowerState/{power_state}",
                    "vm_size": AZURE_SIZES[(service_index * 2 + index) % len(AZURE_SIZES)],
                    "resource_group": f"rg-{service_index % 5}",
                    "tags": {"service": service, "env": "prod"},
                }
            )

        for index in range(logs_per_service):
            is_error = (service_index * 5 + index) % 4 != 0
            tables["_world_dd_logs"]["rows"].append(
                {
                    "timestamp": f"now-{1 + index * 3}m",
                    "service": service if index % 15 else None,
                    "status": "error" if is_error else "info",
                    "env": "prod" if index % 5 else "staging",
                    "source": "app",
                    "message": ERROR_MESSAGES[(service_index + index) % len(ERROR_MESSAGES)],
                    "host": f"{service}-host-{index % hosts_per_service}",
                }
            )

        for index in range(spans_per_service):
            tables["_world_dd_spans"]["rows"].append(
                {
                    "timestamp": f"now-{1 + index * 2}m",
                    "service": service if index % 19 else None,
                    "@duration": 25_000_000 + ((service_index * 17 + index * 13) % 24) * 9_000_000,
                    "env": "prod" if index % 6 else "staging",
                    "resource_name": SPAN_RESOURCES[(service_index + index) % len(SPAN_RESOURCES)],
                    "status": "error" if (service_index + index) % 7 == 0 else "ok",
                }
            )

    for service_index, service in enumerate(metric_services):
        env = "prod" if service_index % 5 != 0 else "staging"
        datacenter = DATACENTERS[service_index % len(DATACENTERS)]
        namespace = service.removesuffix("-service").removesuffix("-worker")
        deployment = f"{service}-deployment"
        for point_index in range(points):
            timestamp = point_index * 60
            for host_index in range(hosts_per_service):
                host = f"{service}-host-{host_index}"
                for core in range(2):
                    _metric_point(
                        metric_rows,
                        "system.cpu.user",
                        timestamp,
                        10 + service_index * 2 + host_index * 3 + core * 5 + point_index,
                        {
                            "service": service,
                            "host": host,
                            "core": str(core),
                            "env": env,
                            "datacenter": datacenter,
                        },
                    )
                for interface in ("eth0", "eth1"):
                    _metric_point(
                        metric_rows,
                        "system.net.bytes_rcvd",
                        timestamp,
                        10_000 + service_index * 500 + host_index * 200 + point_index * 100,
                        {
                            "service": service,
                            "host": host,
                            "interface": interface,
                            "env": env,
                            "datacenter": datacenter,
                        },
                    )

            for pod_index in range(3):
                _metric_point(
                    metric_rows,
                    "kubernetes.memory.usage_pct",
                    timestamp,
                    0.35 + service_index * 0.015 + pod_index * 0.04 + point_index * 0.005,
                    {
                        "service": service,
                        "pod": f"{service}-{pod_index}",
                        "cluster": K8S_CLUSTERS[service_index % len(K8S_CLUSTERS)],
                        "env": env,
                    },
                )
            for cluster_index in range(2):
                pod_service = f"{service}-canary" if service_index % 4 == 0 else service
                common_tags = {
                    "service": pod_service,
                    "kube_deployment": deployment,
                    "kube_namespace": namespace,
                    "cluster": K8S_CLUSTERS[cluster_index],
                    "datacenter": DATACENTERS[cluster_index],
                    "env": env,
                }
                _metric_point(
                    metric_rows,
                    "kubernetes.pods.running",
                    timestamp,
                    2 + service_index % 5 + cluster_index + point_index % 3,
                    common_tags,
                )
                _metric_point(
                    metric_rows,
                    "kubernetes.containers.restarts",
                    timestamp,
                    (service_index + cluster_index + point_index) % 6,
                    common_tags,
                )

            for endpoint_index, endpoint in enumerate(("create", "read", "update")):
                _metric_point(
                    metric_rows,
                    "trace.grpc.server.hits",
                    timestamp,
                    60 + service_index * 12 + endpoint_index * 20 + point_index * 6,
                    {
                        "service": service,
                        "endpoint": endpoint,
                        "env": env,
                        "datacenter": datacenter,
                    },
                )
            for endpoint_index, endpoint in enumerate(HTTP_ENDPOINTS):
                for status_code in ("200", "503"):
                    _metric_point(
                        metric_rows,
                        "trace.http.request.hits",
                        timestamp,
                        (100 if status_code == "200" else 5)
                        + service_index * 3
                        + endpoint_index
                        + point_index,
                        {
                            "service": service,
                            "endpoint": endpoint,
                            "status_code": status_code,
                            "env": env,
                        },
                    )

    for group_index in range(4):
        for topic_index in range(3):
            for partition in range(4):
                for point_index in range(points):
                    _metric_point(
                        metric_rows,
                        "kafka.lag.partition.time_lag.ingestion",
                        point_index * 60,
                        20 + group_index * 50 + topic_index * 12 + partition * 5 + point_index * 7,
                        {
                            "consumer_group": f"group-{group_index}",
                            "topic": f"topic-{topic_index}",
                            "partition": str(partition),
                            "datacenter": DATACENTERS[group_index % len(DATACENTERS)],
                            "env": "prod",
                        },
                    )

    for cluster_index in range(4):
        for host_index in range(2):
            for point_index in range(points):
                _metric_point(
                    metric_rows,
                    "postgresql.replication_delay",
                    point_index * 60,
                    3 + cluster_index * 11 + host_index * 5 + point_index * 2,
                    {
                        "service": f"postgres-{cluster_index}",
                        "dbclusteridentifier": f"postgres-cluster-{cluster_index}",
                        "host": f"postgres-{cluster_index}-host-{host_index}",
                        "datacenter": DATACENTERS[cluster_index % len(DATACENTERS)],
                        "env": "prod",
                    },
                )
                _metric_point(
                    metric_rows,
                    "redis.mem.used",
                    point_index * 60,
                    100_000_000 + cluster_index * 20_000_000 + host_index * 5_000_000 + point_index * 1_000_000,
                    {
                        "cache": f"redis-cache-{cluster_index}",
                        "redis_host": f"redis-{cluster_index}-host-{host_index}",
                        "datacenter": DATACENTERS[cluster_index % len(DATACENTERS)],
                        "env": "prod",
                    },
                )

    return {"tables": tables, "metrics": dict(metric_rows)}


def _merge_world(base: dict[str, Any], overrides: Mapping[str, Any]) -> dict[str, Any]:
    for table_name, table in overrides.get("tables", {}).items():
        if table_name not in base["tables"]:
            base["tables"][table_name] = deepcopy(table)
            continue
        base["tables"][table_name]["rows"].extend(deepcopy(table.get("rows", [])))
    for metric_name, rows in overrides.get("metrics", {}).items():
        base["metrics"].setdefault(metric_name, []).extend(deepcopy(rows))
    return base


def materialize_world(definition: Mapping[str, Any]) -> dict[str, Any]:
    """Expand compact generation config into concrete tables and metric points."""
    generation = definition.get("generation")
    if not generation:
        return deepcopy(dict(definition))
    if generation.get("profile") != "operations_v1":
        raise ValueError(f"Unsupported Datadog world profile: {generation.get('profile')}")

    world = _operations_v1(
        int(generation.get("seed", 0)),
        generation.get("scale", {}),
    )
    world["generation"] = deepcopy(generation)
    return _merge_world(world, definition)
