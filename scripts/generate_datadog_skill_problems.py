#!/usr/bin/env -S uv run python
"""Generate Datadog-domain benchmark tasks with reproducible expected outputs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.evaluators.datadog_query_evaluator import DatadogWorld  # noqa: E402


ROOT = Path(__file__).parent.parent
PROBLEMS_DIR = ROOT / "problems" / "datadog"
WORLD_PATH = PROBLEMS_DIR / "worlds" / "base.yaml"
GENERATED_BY = "scripts/generate_datadog_skill_problems.py"


DDSQL_TASKS = [
    (
        "aws_ec2_stopped_by_region_architecture",
        "Public DDSQL - Stopped EC2 Instances by Region and Architecture",
        "Generate a public DDSQL inventory query for stopped EC2 cohorts",
        "Write a public DDSQL query against `aws.ec2_instance` that counts stopped instances by region and architecture. Return `region`, `architecture`, and `COUNT(*) AS stopped_instances`. Require `json_extract_path_text(state, 'name') = 'stopped'`. Group by `region, architecture`, order by `stopped_instances DESC, region, architecture`, and paginate with `OFFSET 0 LIMIT 30`.",
        "SELECT region, architecture, COUNT(*) AS stopped_instances FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'stopped' GROUP BY region, architecture ORDER BY stopped_instances DESC, region, architecture OFFSET 0 LIMIT 30",
    ),
    (
        "aws_ec2_running_vcpus_by_instance_type",
        "Public DDSQL - Running EC2 vCPUs by Instance Type",
        "Generate a public DDSQL capacity query for running EC2 instance types",
        "Write a public DDSQL query against `aws.ec2_instance` that summarizes running capacity by instance type. Return `instance_type`, `COUNT(*) AS running_instances`, and `SUM(vcpu_count) AS running_vcpus`. Require running instances with `json_extract_path_text(state, 'name') = 'running'`. Group by `instance_type`, order by `running_vcpus DESC, instance_type`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT instance_type, COUNT(*) AS running_instances, SUM(vcpu_count) AS running_vcpus FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY instance_type ORDER BY running_vcpus DESC, instance_type OFFSET 0 LIMIT 20",
    ),
    (
        "aws_ec2_running_by_owner",
        "Public DDSQL - Running EC2 Instances by Owner",
        "Generate a public DDSQL ownership query for running EC2 instances",
        "Write a public DDSQL query against `aws.ec2_instance` that counts running instances by owner. Define `owner` as `COALESCE(tags->'service', tags->'team', 'unknown')`. Return `owner`, `COUNT(*) AS running_instances`, and `SUM(vcpu_count) AS running_vcpus`. Require running instances with `json_extract_path_text(state, 'name') = 'running'`. Group by same owner expression, retain groups with at least `3` instances, order by `running_instances DESC, owner`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT COALESCE(tags->'service', tags->'team', 'unknown') AS owner, COUNT(*) AS running_instances, SUM(vcpu_count) AS running_vcpus FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY COALESCE(tags->'service', tags->'team', 'unknown') HAVING COUNT(*) >= 3 ORDER BY running_instances DESC, owner OFFSET 0 LIMIT 50",
    ),
    (
        "aws_ec2_state_by_region",
        "Public DDSQL - EC2 State Inventory by Region",
        "Generate a public DDSQL state distribution query for EC2 inventory",
        "Write a public DDSQL query against `aws.ec2_instance` that counts inventory by region and state. Return `region`, `json_extract_path_text(state, 'name') AS state_name`, and `COUNT(*) AS instance_count`. Group by region and same state expression, order by `instance_count DESC, region, state_name`, and paginate with `OFFSET 0 LIMIT 30`.",
        "SELECT region, json_extract_path_text(state, 'name') AS state_name, COUNT(*) AS instance_count FROM aws.ec2_instance GROUP BY region, json_extract_path_text(state, 'name') ORDER BY instance_count DESC, region, state_name OFFSET 0 LIMIT 30",
    ),
    (
        "aws_ebs_available_by_owner",
        "Public DDSQL - Available EBS Volumes by Owner",
        "Generate a public DDSQL ownership query for unattached EBS volumes",
        "Write a public DDSQL query against `aws.ebs_volume` for unattached volumes. Define `owner` as `COALESCE(tags->'service', tags->'team', 'unknown')`. Return `owner`, `COUNT(*) AS volume_count`, and `SUM(size) AS total_size_gb`. Require `state = 'available'`. Group by same owner expression, order by `total_size_gb DESC, owner`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT COALESCE(tags->'service', tags->'team', 'unknown') AS owner, COUNT(*) AS volume_count, SUM(size) AS total_size_gb FROM aws.ebs_volume WHERE state = 'available' GROUP BY COALESCE(tags->'service', tags->'team', 'unknown') ORDER BY total_size_gb DESC, owner OFFSET 0 LIMIT 50",
    ),
    (
        "aws_ebs_in_use_by_region",
        "Public DDSQL - Attached EBS Storage by Region",
        "Generate a public DDSQL regional query for attached EBS storage",
        "Write a public DDSQL query against `aws.ebs_volume` for attached volumes. Return `region`, `COUNT(*) AS attached_volumes`, and `SUM(size) AS attached_size_gb`. Require `state = 'in-use'`. Group by `region`, order by `attached_size_gb DESC, region`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT region, COUNT(*) AS attached_volumes, SUM(size) AS attached_size_gb FROM aws.ebs_volume WHERE state = 'in-use' GROUP BY region ORDER BY attached_size_gb DESC, region OFFSET 0 LIMIT 20",
    ),
    (
        "aws_ebs_high_iops_by_region",
        "Public DDSQL - High IOPS EBS Volumes by Region",
        "Generate a public DDSQL query for provisioned EBS IOPS cohorts",
        "Write a public DDSQL query against `aws.ebs_volume` that finds high-IOPS volumes. Return `region`, `COUNT(*) AS high_iops_volumes`, and `SUM(iops) AS provisioned_iops`. Require `COALESCE(iops, 0) >= 2500`. Group by `region`, order by `provisioned_iops DESC, region`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT region, COUNT(*) AS high_iops_volumes, SUM(iops) AS provisioned_iops FROM aws.ebs_volume WHERE COALESCE(iops, 0) >= 2500 GROUP BY region ORDER BY provisioned_iops DESC, region OFFSET 0 LIMIT 20",
    ),
    (
        "aws_ebs_storage_by_state_region",
        "Public DDSQL - EBS Storage by State and Region",
        "Generate a public DDSQL storage-distribution query for EBS inventory",
        "Write a public DDSQL query against `aws.ebs_volume` that summarizes storage by state and region. Return `state`, `region`, `COUNT(*) AS volume_count`, and `SUM(size) AS total_size_gb`. Group by `state, region`, order by `total_size_gb DESC, state, region`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT state, region, COUNT(*) AS volume_count, SUM(size) AS total_size_gb FROM aws.ebs_volume GROUP BY state, region ORDER BY total_size_gb DESC, state, region OFFSET 0 LIMIT 20",
    ),
    (
        "k8s_restarts_by_namespace",
        "Public DDSQL - Kubernetes Restarts by Namespace",
        "Generate a public DDSQL query for Kubernetes restart pressure",
        "Write a public DDSQL query against `k8s.pods` that summarizes restarts by namespace. Return `namespace`, `SUM(restart_count) AS total_restarts`, and `COUNT(*) AS pod_count`. Group by `namespace`, retain groups with at least `20` restarts, order by `total_restarts DESC, namespace`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT namespace, SUM(restart_count) AS total_restarts, COUNT(*) AS pod_count FROM k8s.pods GROUP BY namespace HAVING SUM(restart_count) >= 20 ORDER BY total_restarts DESC, namespace OFFSET 0 LIMIT 50",
    ),
    (
        "k8s_phase_by_cluster",
        "Public DDSQL - Kubernetes Pod Phases by Cluster",
        "Generate a public DDSQL query for Kubernetes phase distribution",
        "Write a public DDSQL query against `k8s.pods` that counts pods by cluster and phase. Return `cluster_name`, `status_phase`, and `COUNT(*) AS pod_count`. Group by `cluster_name, status_phase`, order by `pod_count DESC, cluster_name, status_phase`, and paginate with `OFFSET 0 LIMIT 30`.",
        "SELECT cluster_name, status_phase, COUNT(*) AS pod_count FROM k8s.pods GROUP BY cluster_name, status_phase ORDER BY pod_count DESC, cluster_name, status_phase OFFSET 0 LIMIT 30",
    ),
    (
        "k8s_running_by_cluster",
        "Public DDSQL - Running Kubernetes Pods by Cluster",
        "Generate a public DDSQL query for Kubernetes running-pod capacity",
        "Write a public DDSQL query against `k8s.pods` that counts running pods by cluster. Return `cluster_name` and `COUNT(*) AS running_pods`. Require `status_phase = 'Running'`. Group by `cluster_name`, order by `running_pods DESC, cluster_name`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT cluster_name, COUNT(*) AS running_pods FROM k8s.pods WHERE status_phase = 'Running' GROUP BY cluster_name ORDER BY running_pods DESC, cluster_name OFFSET 0 LIMIT 20",
    ),
    (
        "k8s_high_restart_services",
        "Public DDSQL - High Restart Kubernetes Services",
        "Generate a public DDSQL query for Kubernetes service restart hotspots",
        "Write a public DDSQL query against `k8s.pods` that identifies service restart hotspots. Define `service` as `COALESCE(tags->'service', namespace, 'unknown')`. Return `service`, `SUM(restart_count) AS total_restarts`, and `COUNT(*) AS pod_count`. Group by same service expression, retain groups with at least `20` restarts, order by `total_restarts DESC, service`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT COALESCE(tags->'service', namespace, 'unknown') AS service, SUM(restart_count) AS total_restarts, COUNT(*) AS pod_count FROM k8s.pods GROUP BY COALESCE(tags->'service', namespace, 'unknown') HAVING SUM(restart_count) >= 20 ORDER BY total_restarts DESC, service OFFSET 0 LIMIT 50",
    ),
    (
        "gcp_terminated_by_zone_machine_type",
        "Public DDSQL - Terminated GCP Instances by Zone and Type",
        "Generate a public DDSQL query for terminated GCP cohorts",
        "Write a public DDSQL query against `gcp.compute_instance` that counts terminated instances by zone and machine type. Extract `machine_type_name` with `SPLIT_PART(machine_type, '/', 11)`. Return `zone`, `machine_type_name`, and `COUNT(*) AS terminated_instances`. Require `gcp_status = 'TERMINATED'`. Group by zone and same type expression, order by `terminated_instances DESC, zone, machine_type_name`, and paginate with `OFFSET 0 LIMIT 30`.",
        "SELECT zone, SPLIT_PART(machine_type, '/', 11) AS machine_type_name, COUNT(*) AS terminated_instances FROM gcp.compute_instance WHERE gcp_status = 'TERMINATED' GROUP BY zone, SPLIT_PART(machine_type, '/', 11) ORDER BY terminated_instances DESC, zone, machine_type_name OFFSET 0 LIMIT 30",
    ),
    (
        "gcp_running_by_project",
        "Public DDSQL - Running GCP Instances by Project",
        "Generate a public DDSQL project-capacity query for GCP",
        "Write a public DDSQL query against `gcp.compute_instance` that counts running instances by project. Return `project_id` and `COUNT(*) AS running_instances`. Require `gcp_status = 'RUNNING'`. Group by `project_id`, order by `running_instances DESC, project_id`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT project_id, COUNT(*) AS running_instances FROM gcp.compute_instance WHERE gcp_status = 'RUNNING' GROUP BY project_id ORDER BY running_instances DESC, project_id OFFSET 0 LIMIT 20",
    ),
    (
        "gcp_inventory_by_zone",
        "Public DDSQL - GCP Instance Inventory by Zone",
        "Generate a public DDSQL zone-distribution query for GCP",
        "Write a public DDSQL query against `gcp.compute_instance` that counts all instances by zone. Return `zone` and `COUNT(*) AS instance_count`. Group by `zone`, order by `instance_count DESC, zone`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT zone, COUNT(*) AS instance_count FROM gcp.compute_instance GROUP BY zone ORDER BY instance_count DESC, zone OFFSET 0 LIMIT 20",
    ),
    (
        "azure_inventory_by_location_group",
        "Public DDSQL - Azure VM Inventory by Location and Resource Group",
        "Generate a public DDSQL resource-group inventory query for Azure VMs",
        "Write a public DDSQL query against `azure.virtual_machine_instance` that counts VMs by location and resource group. Return `location`, `resource_group`, and `COUNT(*) AS vm_count`. Group by `location, resource_group`, order by `vm_count DESC, location, resource_group`, and paginate with `OFFSET 0 LIMIT 30`.",
        "SELECT location, resource_group, COUNT(*) AS vm_count FROM azure.virtual_machine_instance GROUP BY location, resource_group ORDER BY vm_count DESC, location, resource_group OFFSET 0 LIMIT 30",
    ),
    (
        "azure_running_by_resource_group",
        "Public DDSQL - Running Azure VMs by Resource Group",
        "Generate a public DDSQL query for running Azure VM cohorts",
        "Write a public DDSQL query against `azure.virtual_machine_instance` that counts running VMs by resource group. Return `resource_group` and `COUNT(*) AS running_vms`. Require `LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/running%'`. Group by `resource_group`, order by `running_vms DESC, resource_group`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT resource_group, COUNT(*) AS running_vms FROM azure.virtual_machine_instance WHERE LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/running%' GROUP BY resource_group ORDER BY running_vms DESC, resource_group OFFSET 0 LIMIT 20",
    ),
    (
        "azure_non_running_by_location",
        "Public DDSQL - Non-Running Azure VMs by Location",
        "Generate a public DDSQL query for non-running Azure VM inventory",
        "Write a public DDSQL query against `azure.virtual_machine_instance` that counts non-running VMs by location. Return `location` and `COUNT(*) AS non_running_vms`. Require `LOWER(CAST(instance_view AS VARCHAR)) NOT LIKE '%powerstate/running%'`. Group by `location`, order by `non_running_vms DESC, location`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT location, COUNT(*) AS non_running_vms FROM azure.virtual_machine_instance WHERE LOWER(CAST(instance_view AS VARCHAR)) NOT LIKE '%powerstate/running%' GROUP BY location ORDER BY non_running_vms DESC, location OFFSET 0 LIMIT 20",
    ),
    (
        "agent_enabled_integrations_by_type",
        "Public DDSQL - Enabled Agent Integrations by Type",
        "Generate a public DDSQL query for enabled Agent check coverage",
        "Write a public DDSQL query against `dd.datadog_agent_integrations` that counts enabled checks by type. Return `type AS integration_type` and `COUNT(*) AS enabled_checks`. Require `enabled = TRUE`. Group by `type`, order by `enabled_checks DESC, integration_type`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT type AS integration_type, COUNT(*) AS enabled_checks FROM dd.datadog_agent_integrations WHERE enabled = TRUE GROUP BY type ORDER BY enabled_checks DESC, integration_type OFFSET 0 LIMIT 20",
    ),
    (
        "agent_integrations_by_service",
        "Public DDSQL - Agent Integration Coverage by Service",
        "Generate a public DDSQL query for Agent check coverage by service",
        "Write a public DDSQL query against `dd.datadog_agent_integrations` that counts checks by service. Return `service` and `COUNT(*) AS integration_count`. Group by `service`, order by `integration_count DESC, service`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT service, COUNT(*) AS integration_count FROM dd.datadog_agent_integrations GROUP BY service ORDER BY integration_count DESC, service OFFSET 0 LIMIT 50",
    ),
    (
        "logs_prod_errors_by_host",
        "Public DDSQL - Production Error Logs by Host",
        "Generate a public DDSQL logs query for host-level error hotspots",
        "Write a public DDSQL query using `dd.logs(...)` that counts production error logs by host over last hour. Call `dd.logs` with `columns => ARRAY['timestamp','service','status','env','host']`, `filter => 'status:error'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, status VARCHAR, env VARCHAR, host VARCHAR)`. Return `host`, `COUNT(*) AS error_logs`, and `COUNT(DISTINCT service) AS affected_services`. Require `env = 'prod'`. Group by host, order by `error_logs DESC, host`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT host, COUNT(*) AS error_logs, COUNT(DISTINCT service) AS affected_services FROM dd.logs(columns => ARRAY['timestamp','service','status','env','host'], filter => 'status:error', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, status VARCHAR, env VARCHAR, host VARCHAR) WHERE env = 'prod' GROUP BY host ORDER BY error_logs DESC, host OFFSET 0 LIMIT 50",
    ),
    (
        "logs_errors_by_message",
        "Public DDSQL - Error Logs by Message",
        "Generate a public DDSQL logs query for error-message clustering",
        "Write a public DDSQL query using `dd.logs(...)` that clusters errors by message over last hour. Call `dd.logs` with `columns => ARRAY['timestamp','status','message']`, `filter => 'status:error'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, status VARCHAR, message VARCHAR)`. Return `message` and `COUNT(*) AS error_logs`. Group by message, order by `error_logs DESC, message`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT message, COUNT(*) AS error_logs FROM dd.logs(columns => ARRAY['timestamp','status','message'], filter => 'status:error', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, status VARCHAR, message VARCHAR) GROUP BY message ORDER BY error_logs DESC, message OFFSET 0 LIMIT 20",
    ),
    (
        "spans_slow_by_resource",
        "Public DDSQL - Slow Spans by Resource",
        "Generate a public DDSQL spans query for slow resource cohorts",
        "Write a public DDSQL query using `dd.spans(...)` that counts slow spans by resource over last hour. Call `dd.spans` with `columns => ARRAY['timestamp','service','@duration','resource_name']`, `filter => 'service:*'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, \"@duration\" DECIMAL, resource_name VARCHAR)`. Return `resource_name`, `COUNT(*) AS slow_spans`, and `APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY \"@duration\") AS p95_duration_ns`. Require non-null service and duration at least `150000000`. Group by resource, order by `slow_spans DESC, resource_name`, and paginate with `OFFSET 0 LIMIT 20`.",
        "SELECT resource_name, COUNT(*) AS slow_spans, APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY \"@duration\") AS p95_duration_ns FROM dd.spans(columns => ARRAY['timestamp','service','@duration','resource_name'], filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, \"@duration\" DECIMAL, resource_name VARCHAR) WHERE service IS NOT NULL AND \"@duration\" >= 150000000 GROUP BY resource_name ORDER BY slow_spans DESC, resource_name OFFSET 0 LIMIT 20",
    ),
    (
        "spans_errors_by_service_resource",
        "Public DDSQL - Error Spans by Service and Resource",
        "Generate a public DDSQL spans query for service-resource errors",
        "Write a public DDSQL query using `dd.spans(...)` that counts error spans by service and resource over last hour. Call `dd.spans` with `columns => ARRAY['timestamp','service','status','resource_name']`, `filter => 'service:*'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, status VARCHAR, resource_name VARCHAR)`. Return `service`, `resource_name`, and `COUNT(*) AS error_spans`. Require non-null service and `status = 'error'`. Group by service and resource, order by `error_spans DESC, service, resource_name`, and paginate with `OFFSET 0 LIMIT 50`.",
        "SELECT service, resource_name, COUNT(*) AS error_spans FROM dd.spans(columns => ARRAY['timestamp','service','status','resource_name'], filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, status VARCHAR, resource_name VARCHAR) WHERE service IS NOT NULL AND status = 'error' GROUP BY service, resource_name ORDER BY error_spans DESC, service, resource_name OFFSET 0 LIMIT 50",
    ),
]


METRIC_TASKS = [
    ("cpu_max_prod_by_service", "Production Peak CPU by Service", "maximum `system.cpu.user`, restricted to production scopes with a `service` tag, grouped by `service`, with a five-minute maximum rollup", "max:system.cpu.user{env:prod,service:*} by {service}.rollup(max, 300)"),
    ("cpu_avg_staging_by_host", "Staging CPU by Host", "average `system.cpu.user`, restricted to staging scopes, grouped by `host`, with a five-minute average rollup", "avg:system.cpu.user{env:staging} by {host}.rollup(avg, 300)"),
    ("cpu_sum_prod_by_datacenter", "Production CPU by Datacenter", "summed `system.cpu.user`, restricted to production scopes, grouped by `datacenter`, with a five-minute sum rollup", "sum:system.cpu.user{env:prod} by {datacenter}.rollup(sum, 300)"),
    ("cpu_count_prod_by_service", "Production CPU Series Count by Service", "counted `system.cpu.user`, restricted to production scopes with a service tag, grouped by `service`, with a five-minute sum rollup", "count:system.cpu.user{env:prod,service:*} by {service}.rollup(sum, 300)"),
    ("network_prod_by_host_rate", "Production Network Ingress Rate by Host", "summed `system.net.bytes_rcvd`, restricted to production scopes, grouped by `host`, converted to a rate, with a five-minute average rollup", "sum:system.net.bytes_rcvd{env:prod} by {host}.as_rate().rollup(avg, 300)"),
    ("network_prod_by_datacenter", "Production Network Ingress by Datacenter", "summed `system.net.bytes_rcvd`, restricted to production scopes, grouped by `datacenter`, with a five-minute sum rollup", "sum:system.net.bytes_rcvd{env:prod} by {datacenter}.rollup(sum, 300)"),
    ("memory_prod_by_cluster_service", "Production Kubernetes Memory by Cluster and Service", "average `kubernetes.memory.usage_pct`, restricted to production scopes, grouped by `cluster` and `service`, with a five-minute maximum rollup", "avg:kubernetes.memory.usage_pct{env:prod} by {cluster,service}.rollup(max, 300)"),
    ("memory_staging_by_service", "Staging Kubernetes Memory by Service", "maximum `kubernetes.memory.usage_pct`, restricted to staging scopes, grouped by `service`, with a five-minute maximum rollup", "max:kubernetes.memory.usage_pct{env:staging} by {service}.rollup(max, 300)"),
    ("pods_prod_by_cluster_deployment", "Production Running Pods by Cluster and Deployment", "summed `kubernetes.pods.running`, restricted to production scopes, grouped by `cluster` and `kube_deployment`, with a five-minute average rollup", "sum:kubernetes.pods.running{env:prod} by {cluster,kube_deployment}.rollup(avg, 300)"),
    ("pods_canary_by_service", "Canary Running Pods Rollup by Service", "summed `kubernetes.pods.running`, restricted to service tags ending in `-canary`, grouped by `service`, with a five-minute minimum rollup", "sum:kubernetes.pods.running{service:*-canary} by {service}.rollup(min, 300)"),
    ("restarts_prod_by_cluster", "Production Kubernetes Restarts by Cluster", "summed `kubernetes.containers.restarts`, restricted to production scopes, grouped by `cluster`, with a five-minute sum rollup", "sum:kubernetes.containers.restarts{env:prod} by {cluster}.rollup(sum, 300)"),
    ("restarts_canary_by_service", "Canary Kubernetes Restarts by Service", "maximum `kubernetes.containers.restarts`, restricted to service tags ending in `-canary`, grouped by `service`, with a five-minute maximum rollup", "max:kubernetes.containers.restarts{service:*-canary} by {service}.rollup(max, 300)"),
    ("grpc_prod_by_datacenter_rate", "Production gRPC Rate by Datacenter", "summed `trace.grpc.server.hits`, restricted to production scopes, grouped by `datacenter`, converted to a rate, with a five-minute average rollup", "sum:trace.grpc.server.hits{env:prod} by {datacenter}.as_rate().rollup(avg, 300)"),
    ("grpc_read_endpoint_rate", "gRPC Read Endpoint Rate by Service", "summed `trace.grpc.server.hits`, restricted to endpoint `read`, grouped by `service`, converted to a rate, with a five-minute maximum rollup", "sum:trace.grpc.server.hits{endpoint:read} by {service}.as_rate().rollup(max, 300)"),
    ("grpc_sum_by_service", "gRPC Hits by Service Rollup", "summed `trace.grpc.server.hits`, restricted to scopes with a service tag, grouped by `service`, with a five-minute sum rollup", "sum:trace.grpc.server.hits{service:*} by {service}.rollup(sum, 300)"),
    ("http_prod_success_rate_service", "Production HTTP Success Rate by Service", "summed `trace.http.request.hits`, restricted to production scopes with `status_code:200`, grouped by `service`, converted to a rate, with a five-minute average rollup", "sum:trace.http.request.hits{env:prod,status_code:200} by {service}.as_rate().rollup(avg, 300)"),
    ("http_prod_5xx_rate_endpoint", "Production HTTP 5xx Rate by Endpoint", "summed `trace.http.request.hits`, restricted to production scopes with `status_code:5*`, grouped by `endpoint`, converted to a rate, with a five-minute maximum rollup", "sum:trace.http.request.hits{env:prod,status_code:5*} by {endpoint}.as_rate().rollup(max, 300)"),
    ("http_staging_total_rate", "Staging HTTP Request Rate by Service", "summed `trace.http.request.hits`, restricted to staging scopes, grouped by `service`, converted to a rate, with a five-minute average rollup", "sum:trace.http.request.hits{env:staging} by {service}.as_rate().rollup(avg, 300)"),
    ("kafka_prod_group_topic", "Production Kafka Lag by Group and Topic", "maximum `kafka.lag.partition.time_lag.ingestion`, restricted to production scopes, grouped by `consumer_group` and `topic`, with a five-minute maximum rollup", "max:kafka.lag.partition.time_lag.ingestion{env:prod} by {consumer_group,topic}.rollup(max, 300)"),
    ("kafka_eu_group_partition", "EU Kafka Lag by Group and Partition", "average `kafka.lag.partition.time_lag.ingestion`, restricted to EU production scopes, grouped by `consumer_group` and `partition`, with a five-minute average rollup", "avg:kafka.lag.partition.time_lag.ingestion{env:prod,datacenter:eu*} by {consumer_group,partition}.rollup(avg, 300)"),
    ("postgres_avg_cluster", "PostgreSQL Replication Delay by Cluster", "average `postgresql.replication_delay`, restricted to production scopes, grouped by `dbclusteridentifier`, with a five-minute average rollup", "avg:postgresql.replication_delay{env:prod} by {dbclusteridentifier}.rollup(avg, 300)"),
    ("postgres_max_datacenter", "PostgreSQL Replication Delay by Datacenter", "maximum `postgresql.replication_delay`, restricted to production scopes, grouped by `datacenter`, with a five-minute maximum rollup", "max:postgresql.replication_delay{env:prod} by {datacenter}.rollup(max, 300)"),
    ("redis_avg_cache", "Redis Memory by Cache", "average `redis.mem.used`, restricted to production scopes, grouped by `cache`, with a five-minute average rollup", "avg:redis.mem.used{env:prod} by {cache}.rollup(avg, 300)"),
    ("redis_sum_datacenter", "Redis Memory by Datacenter", "summed `redis.mem.used`, restricted to production scopes, grouped by `datacenter`, with a five-minute maximum rollup", "sum:redis.mem.used{env:prod} by {datacenter}.rollup(max, 300)"),
]


ANALYSIS_TASKS = [
    (
        "error_budget_burn_rate",
        "Datadog Analysis - Error Budget Burn Rate",
        "Compute SLO error-budget consumption from request volumes and errors.",
        [
            (
                "A 99.9% availability SLO receives 2,000,000 requests with 4,000 errors. What multiple of allowed errors was consumed?",
                "2x | 2×",
            ),
            ("A 99.95% availability SLO receives 8,000,000 requests with 2,000 errors. What percentage of error budget was consumed?", "50%"),
            ("A 99.9% SLO allows 10,000 errors in its window. If 7,250 errors occurred, how many errors remain in budget?", "2750"),
            (
                "A service consumed 18% of a 30-day error budget in 3 days. What is its burn-rate multiple relative to even consumption?",
                "1.8x | 1.8×",
            ),
        ],
    ),
    (
        "latency_percentile_deltas",
        "Datadog Analysis - Latency Percentile Deltas",
        "Analyze latency percentile changes during incidents.",
        [
            ("Baseline p95 latency is 240 ms and incident p95 is 420 ms. What is percentage increase?", "75%"),
            ("A service p99 falls from 900 ms to 630 ms after rollback. What is percentage decrease?", "30%"),
            (
                "Endpoint A p95 moves 180 to 270 ms; endpoint B moves 500 to 650 ms. Which endpoint has larger percentage regression?",
                "Endpoint A\nA",
            ),
            (
                "p50 is 80 ms and p95 is 320 ms. What is p95-to-p50 ratio?",
                "4x | 4× | 4:1",
            ),
        ],
    ),
    (
        "metric_rate_rollups",
        "Datadog Analysis - Metric Rate and Rollup Math",
        "Compute rates and rollups from telemetry counters.",
        [
            ("A counter rises from 12,000 to 15,600 over 60 seconds. What is average per-second rate?", "60"),
            ("Five one-minute error counts are 12, 18, 10, 20, 15. What is five-minute sum rollup?", "75"),
            ("Five CPU samples are 20, 30, 40, 50, 60 percent. What is average rollup?", "40%"),
            ("A byte counter rises by 9,000,000 over 300 seconds. What is bytes-per-second rate?", "30000"),
        ],
    ),
    (
        "apdex_analysis",
        "Datadog Analysis - Apdex Calculation",
        "Compute Apdex from satisfied, tolerating, and frustrated requests.",
        [
            ("Out of 1,000 requests, 700 are satisfied and 200 tolerating. Using Apdex=(satisfied+tolerating/2)/total, what is Apdex?", "0.8"),
            ("Out of 800 requests, 600 are satisfied and 120 tolerating. What is Apdex?", "0.825"),
            ("Out of 2,000 requests, 1,500 are satisfied and 300 tolerating. What is Apdex?", "0.825"),
            ("Out of 500 requests, 450 are satisfied and 40 tolerating. What is Apdex?", "0.94"),
        ],
    ),
    (
        "monitor_windows",
        "Datadog Analysis - Monitor Window Evaluation",
        "Evaluate threshold windows from telemetry samples.",
        [
            ("A monitor alerts when at least 3 consecutive one-minute samples exceed 80. Samples: 72, 85, 91, 88, 79. Does it alert?", "Yes"),
            ("A monitor alerts when at least 4 of last 5 samples are at least 10. Samples: 10, 9, 12, 11, 10. Does it alert?", "Yes"),
            ("A monitor alerts when average of samples exceeds 50. Samples: 40, 55, 65, 35. Does it alert?", "No"),
            ("A recovery requires 3 consecutive samples below 20. Samples: 24, 18, 17, 19. Does it recover?", "Yes"),
        ],
    ),
    (
        "cardinality_estimation",
        "Datadog Analysis - Metric Cardinality Estimation",
        "Estimate custom-metric series cardinality from tag dimensions.",
        [
            ("A metric has 40 services, 3 environments, and 5 regions. Every combination exists. How many series?", "600"),
            ("A metric has 120 hosts, 4 cores per host, and 2 environments. Every combination exists. How many series?", "960"),
            ("A trace metric has 25 services, 8 endpoints per service, and 6 status codes. Every combination exists. How many series?", "1200"),
            ("Removing a 10-value pod tag from a metric with 2,400 series leaves how many series if all other dimensions stay fixed?", "240"),
        ],
    ),
    (
        "capacity_headroom",
        "Datadog Analysis - Capacity Headroom",
        "Compute operational headroom and required replica counts.",
        [
            ("A cluster has 96 vCPUs and current load is 72 vCPUs. What percentage headroom remains?", "25%"),
            ("A service receives 4,500 requests per second. One replica safely handles 600 requests per second. Minimum replicas required?", "8"),
            ("A deployment has 12 replicas using 65% CPU each on average. At same load, how many replicas are needed to target at most 50% average CPU? Round up.", "16"),
            ("Storage is 7.2 TB of a 9 TB limit. What percentage capacity remains?", "20%"),
        ],
    ),
    (
        "log_error_trends",
        "Datadog Analysis - Log Error Trends",
        "Analyze error-log changes and identify operational spikes.",
        [
            ("Error logs rise from 240 per hour to 600 per hour. What is percentage increase?", "150%"),
            ("Services have hourly errors api=80, checkout=220, billing=140. Which service is largest contributor?", "checkout"),
            ("Baseline error count is 50 per minute. Current count is 125 per minute. What is current-to-baseline multiple?", "2.5x"),
            (
                "Errors by minute are 10, 12, 11, 55, 58. Which minute first exceeds 4x first-three-minute average?",
                "minute 4 | 4th minute | fourth minute",
            ),
        ],
    ),
    (
        "availability_weighting",
        "Datadog Analysis - Availability Aggregation",
        "Compute request-weighted availability and error rates.",
        [
            ("Service A has 9,900 successes and 100 errors. What is availability?", "99%\n99.00% (9,900/10,000)\n99.0% availability (9,900/10,000)"),
            (
                "Two endpoints have 900/1000 and 9900/10000 successful requests. What is combined availability?",
                "98.18%\n{{num:98.18 | tol:0.01}} (%)?",
            ),
            ("A service receives 250,000 requests and has 375 errors. What is error rate?", "0.15%"),
            ("Three regions report 10, 20, and 30 errors across 1,000 requests each. What is combined availability?", "98%\n98.00% (60 errors / 3,000 requests)\n98.00% (60 errors/3,000 requests)\n98.0% availability (60 errors/3,000 requests)"),
        ],
    ),
    (
        "trace_sampling",
        "Datadog Analysis - Trace Sampling Estimates",
        "Estimate unsampled trace volumes and sampling effects.",
        [
            ("At 10% sampling, 8,500 traces are retained. Estimate original traces.", "85000"),
            ("A service emits 240,000 spans and retains 36,000. What sampling percentage is retained?", "15%"),
            ("At 25% sampling, 1,200 retained error traces represent how many original error traces?", "4800"),
            (
                "Sampling changes from 20% to 5% with same traffic. Retained trace volume changes by what factor?",
                "0.25x\n4x decrease\n4× decrease\ndecreases by a factor of 4",
            ),
        ],
    ),
]


CODING_TASKS = [
    (
        "aggregate_error_rates",
        "Datadog Coding - Aggregate Error Rates",
        "Aggregate request and error counts per service from log events.",
        "aggregate_error_rates",
        """def aggregate_error_rates(events):
    totals = {}
    for event in events:
        service = event["service"]
        row = totals.setdefault(service, {"requests": 0, "errors": 0, "error_rate": 0.0})
        row["requests"] += 1
        if int(event["status_code"]) >= 500:
            row["errors"] += 1
    for row in totals.values():
        row["error_rate"] = row["errors"] / row["requests"]
    return totals""",
        [
            (([{"service": "api", "status_code": 200}, {"service": "api", "status_code": 503}, {"service": "db", "status_code": 500}],), {"api": {"requests": 2, "errors": 1, "error_rate": 0.5}, "db": {"requests": 1, "errors": 1, "error_rate": 1.0}}),
            (([],), {}),
            (([{"service": "api", "status_code": "200"}, {"service": "api", "status_code": "201"}],), {"api": {"requests": 2, "errors": 0, "error_rate": 0.0}}),
        ],
    ),
    (
        "compute_burn_rate",
        "Datadog Coding - Compute SLO Burn Rate",
        "Compute error-budget burn rate from request counts and SLO target.",
        "compute_burn_rate",
        """def compute_burn_rate(total_requests, error_requests, slo_target):
    if total_requests <= 0:
        return 0.0
    allowed_error_rate = 1.0 - slo_target
    if allowed_error_rate <= 0:
        return float("inf") if error_requests else 0.0
    return (error_requests / total_requests) / allowed_error_rate""",
        [
            ((2_000_000, 4_000, 0.999), 2.0),
            ((8_000_000, 2_000, 0.9995), 0.5),
            ((0, 0, 0.999), 0.0),
                ((100, 0, 1.0), 0.0),
        ],
    ),
    (
        "detect_counter_resets",
        "Datadog Coding - Detect Counter Resets",
        "Convert monotonic counter points into non-negative deltas across resets.",
        "counter_deltas",
        """def counter_deltas(points):
    if not points:
        return []
    deltas = []
    previous = points[0][1]
    for timestamp, value in points[1:]:
        deltas.append([timestamp, value - previous if value >= previous else value])
        previous = value
    return deltas""",
        [
            (([[0, 10], [60, 18], [120, 25]],), [[60, 8], [120, 7]]),
            (([[0, 10], [60, 18], [120, 3], [180, 9]],), [[60, 8], [120, 3], [180, 6]]),
            (([],), []),
            (([[0, 4]],), []),
        ],
    ),
    (
        "rollup_metric_points",
        "Datadog Coding - Roll Up Metric Points",
        "Compute fixed-width average rollups from timestamped metric points.",
        "rollup_average",
        """def rollup_average(points, interval):
    buckets = {}
    for timestamp, value in points:
        bucket = timestamp // interval * interval
        buckets.setdefault(bucket, []).append(value)
    return [[timestamp, sum(values) / len(values)] for timestamp, values in sorted(buckets.items())]""",
        [
            (([[0, 10], [60, 20], [120, 30], [300, 40]], 300), [[0, 20.0], [300, 40.0]]),
            (([[59, 2], [60, 4], [119, 8], [120, 10]], 60), [[0, 2.0], [60, 6.0], [120, 10.0]]),
            (([], 300), []),
        ],
    ),
    (
        "top_latency_services",
        "Datadog Coding - Rank Services by Latency",
        "Rank services by p95 latency with deterministic tie-breaking.",
        "top_latency_services",
        """def top_latency_services(rows, limit):
    ranked = sorted(rows, key=lambda row: (-row["p95_ms"], row["service"]))
    return [row["service"] for row in ranked[:limit]]""",
        [
            (([{"service": "api", "p95_ms": 300}, {"service": "db", "p95_ms": 700}, {"service": "cache", "p95_ms": 500}], 2), ["db", "cache"]),
            (([{"service": "zeta", "p95_ms": 100}, {"service": "alpha", "p95_ms": 100}], 2), ["alpha", "zeta"]),
            (([], 3), []),
        ],
    ),
    (
        "merge_incident_windows",
        "Datadog Coding - Merge Incident Windows",
        "Merge overlapping and touching alert windows.",
        "merge_incident_windows",
        """def merge_incident_windows(windows):
    merged = []
    for start, end in sorted(windows):
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)
    return merged""",
        [
            (([[10, 20], [15, 25], [30, 40]],), [[10, 25], [30, 40]]),
            (([[0, 5], [5, 10], [12, 15]],), [[0, 10], [12, 15]]),
            (([],), []),
        ],
    ),
    (
        "parse_datadog_tags",
        "Datadog Coding - Parse Datadog Tags",
        "Parse Datadog tags while preserving values containing colons.",
        "parse_datadog_tags",
        """def parse_datadog_tags(tags):
    parsed = {}
    for tag in tags:
        key, separator, value = tag.partition(":")
        parsed[key] = value if separator else ""
    return parsed""",
        [
            ((["service:api", "env:prod", "version:1.2.3"],), {"service": "api", "env": "prod", "version": "1.2.3"}),
            ((["url:https://example.test:8443/path", "team:core"],), {"url": "https://example.test:8443/path", "team": "core"}),
            ((["bare"],), {"bare": ""}),
        ],
    ),
    (
        "calculate_rate_series",
        "Datadog Coding - Calculate Metric Rate Series",
        "Convert timestamped counter points into per-second rates with reset handling.",
        "calculate_rate_series",
        """def calculate_rate_series(points):
    rates = []
    for (previous_ts, previous_value), (timestamp, value) in zip(points, points[1:]):
        elapsed = timestamp - previous_ts
        if elapsed <= 0:
            continue
        delta = value - previous_value if value >= previous_value else value
        rates.append([timestamp, delta / elapsed])
    return rates""",
        [
            (([[0, 100], [60, 160], [120, 220]],), [[60, 1.0], [120, 1.0]]),
            (([[0, 100], [60, 10], [120, 70]],), [[60, 1 / 6], [120, 1.0]]),
            (([[0, 5], [0, 8], [30, 38]],), [[30, 1.0]]),
            (([],), []),
        ],
    ),
]


BUGFIX_TASKS = {
    "counter_reset_rate": """---
name: Datadog Bugfix - Counter Reset Rate
description: Fix negative metric rates after counter resets
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Counter metrics can reset after process restarts. Current rate conversion emits negative rates. Treat a decrease as a reset and use current value as interval delta. Preserve timestamp filtering for non-increasing timestamps.

# Files

```path=metrics/rates.py
def calculate_rates(points):
    rates = []
    for (previous_ts, previous_value), (timestamp, value) in zip(points, points[1:]):
        elapsed = timestamp - previous_ts
        if elapsed <= 0:
            continue
        rates.append([timestamp, (value - previous_value) / elapsed])
    return rates
```

```path=tests/test_rates.py
from metrics.rates import calculate_rates


def test_counter_reset_uses_current_value_as_delta():
    assert calculate_rates([[0, 100], [60, 10], [120, 70]]) == [
        [60, 10 / 60],
        [120, 1.0],
    ]


def test_non_increasing_timestamp_is_skipped():
    assert calculate_rates([[0, 5], [0, 8], [30, 38]]) == [[30, 1.0]]
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=metrics/rates.py
def calculate_rates(points):
    rates = []
    for (previous_ts, previous_value), (timestamp, value) in zip(points, points[1:]):
        elapsed = timestamp - previous_ts
        if elapsed <= 0:
            continue
        delta = value - previous_value if value >= previous_value else value
        rates.append([timestamp, delta / elapsed])
    return rates
```
""",
    "tag_value_colons": """---
name: Datadog Bugfix - Tag Values Containing Colons
description: Preserve colons inside Datadog tag values
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Datadog tag values may contain colons, including URL tags. Parser currently crashes or truncates values. Split only on first colon and preserve bare tags with empty values.

# Files

```path=tags/parser.py
def parse_tags(tags):
    parsed = {}
    for tag in tags:
        key, value = tag.split(":")
        parsed[key] = value
    return parsed
```

```path=tests/test_parser.py
from tags.parser import parse_tags


def test_preserves_colons_inside_value():
    assert parse_tags(["url:https://example.test:8443/path"]) == {
        "url": "https://example.test:8443/path"
    }


def test_bare_tag_gets_empty_value():
    assert parse_tags(["service:api", "bare"]) == {"service": "api", "bare": ""}
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=tags/parser.py
def parse_tags(tags):
    parsed = {}
    for tag in tags:
        key, separator, value = tag.partition(":")
        parsed[key] = value if separator else ""
    return parsed
```
""",
    "inclusive_log_window": """---
name: Datadog Bugfix - Inclusive Log Window
description: Include log events exactly at query window boundaries
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Log query windows are inclusive at both boundaries. Current filter drops events exactly at end timestamp. Fix boundary check without including later events.

# Files

```path=logs/windows.py
def filter_logs(events, start_ts, end_ts):
    return [
        event
        for event in events
        if start_ts <= event["timestamp"] < end_ts
    ]
```

```path=tests/test_windows.py
from logs.windows import filter_logs


def test_includes_both_boundaries():
    events = [{"timestamp": 10}, {"timestamp": 20}, {"timestamp": 21}]
    assert filter_logs(events, 10, 20) == [{"timestamp": 10}, {"timestamp": 20}]


def test_excludes_outside_window():
    events = [{"timestamp": 9}, {"timestamp": 10}, {"timestamp": 20}, {"timestamp": 21}]
    assert filter_logs(events, 10, 20) == [{"timestamp": 10}, {"timestamp": 20}]
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=logs/windows.py
def filter_logs(events, start_ts, end_ts):
    return [
        event
        for event in events
        if start_ts <= event["timestamp"] <= end_ts
    ]
```
""",
    "series_cardinality_dedup": """---
name: Datadog Bugfix - Series Cardinality Deduplication
description: Count unique metric tagsets independent of tag order
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Metric cardinality estimator treats same tagset in different orders as different series. Canonicalize tag order before deduplicating while preserving metric name.

# Files

```path=metrics/cardinality.py
def count_series(rows):
    return len({(row["metric"], tuple(row["tags"])) for row in rows})
```

```path=tests/test_cardinality.py
from metrics.cardinality import count_series


def test_tag_order_does_not_create_new_series():
    rows = [
        {"metric": "cpu", "tags": ["service:api", "env:prod"]},
        {"metric": "cpu", "tags": ["env:prod", "service:api"]},
        {"metric": "cpu", "tags": ["service:db", "env:prod"]},
    ]
    assert count_series(rows) == 2


def test_metric_name_remains_part_of_identity():
    rows = [
        {"metric": "cpu", "tags": ["service:api"]},
        {"metric": "memory", "tags": ["service:api"]},
    ]
    assert count_series(rows) == 2
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=metrics/cardinality.py
def count_series(rows):
    return len({(row["metric"], tuple(sorted(row["tags"]))) for row in rows})
```
""",
}


def render_query_task(task, world: DatadogWorld, kind: str) -> str:
    slug, name, description, prompt, query = task
    execute = world.execute_ddsql if kind == "ddsql" else world.execute_metrics
    result = execute(query)
    return f"""---
name: {name}
description: {description}
type: datadog_query
query_kind: {kind}
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: {GENERATED_BY}
  result_order_matters: false
---

# Problem

{prompt}

# Solution

{query}

# Expected Result

```json
{json.dumps(result, indent=2)}
```
"""


def render_metric_task(task, world: DatadogWorld) -> str:
    slug, short_name, prompt, query = task
    return render_query_task(
        (
            slug,
            f"Datadog Metrics - {short_name}",
            f"Generate a Datadog metric query for {short_name.lower()}",
            f"Write a Datadog metric query for {prompt}.",
            query,
        ),
        world,
        "metrics",
    )


def render_analysis_task(task) -> str:
    slug, name, description, cases = task
    rendered_cases = "\n\n".join(
        f"## case_{index}\n{prompt}\n-->\n{expected}"
        for index, (prompt, expected) in enumerate(cases, 1)
    )
    return f"""---
name: {name}
description: {description}
type: qa
weight: 4.0
metadata:
  generated_by: {GENERATED_BY}
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

{rendered_cases}
"""


def render_coding_task(task) -> str:
    slug, name, description, function_name, solution, cases = task
    rendered_cases = "\n\n".join(
        f"{args!r} --> {expected!r}" for args, expected in cases
    )
    return f"""---
name: {name}
description: {description}
type: coding
function_name: {function_name}
weight: 5.0
metadata:
  generated_by: {GENERATED_BY}
---

# Problem

{description}

Write working Python code for `{function_name}`. Preserve deterministic ordering shown by examples.

# Solution

```python
{solution}
```

# Test Cases

```python
{rendered_cases}
```
"""


def generated_files() -> dict[Path, str]:
    files = {}
    world = DatadogWorld.from_path(str(WORLD_PATH))
    try:
        for task in DDSQL_TASKS:
            files[PROBLEMS_DIR / "public_ddsql" / f"{task[0]}.md"] = render_query_task(
                task, world, "ddsql"
            )
        for task in METRIC_TASKS:
            files[PROBLEMS_DIR / "metrics" / f"{task[0]}.md"] = render_metric_task(
                task, world
            )
    finally:
        world.close()

    for task in ANALYSIS_TASKS:
        files[PROBLEMS_DIR / "analysis" / f"{task[0]}.md"] = render_analysis_task(task)
    # Canonical corpus keeps agentic execution focused on bugfix tasks. Coding
    # exercises were slow, low-signal, and less representative than one-shot
    # review and analysis problems.
    for slug, content in BUGFIX_TASKS.items():
        files[PROBLEMS_DIR / "bugfix" / f"{slug}.md"] = content
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    changed = []
    files = generated_files()
    for path, content in sorted(files.items()):
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            changed.append(path)
            if not args.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")

    if args.check and changed:
        print("Outdated generated Datadog skill tasks:")
        for path in changed:
            print(path.relative_to(ROOT))
        raise SystemExit(1)

    action = "Checked" if args.check else "Generated"
    print(f"{action} {len(files)} Datadog skill task(s)")


if __name__ == "__main__":
    main()
