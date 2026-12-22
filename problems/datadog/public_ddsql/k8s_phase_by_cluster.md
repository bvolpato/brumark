---
name: Public DDSQL - Kubernetes Pod Phases by Cluster
description: Generate a public DDSQL query for Kubernetes phase distribution
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that counts pods by cluster and phase. Return `cluster_name`, `status_phase`, and `COUNT(*) AS pod_count`. Group by `cluster_name, status_phase`, order by `pod_count DESC, cluster_name, status_phase`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT cluster_name, status_phase, COUNT(*) AS pod_count FROM k8s.pods GROUP BY cluster_name, status_phase ORDER BY pod_count DESC, cluster_name, status_phase OFFSET 0 LIMIT 30

# Expected Result

```json
[
  {
    "cluster_name": "prod-us1-a",
    "status_phase": "Running",
    "pod_count": 40
  },
  {
    "cluster_name": "prod-eu1-a",
    "status_phase": "Running",
    "pod_count": 39
  },
  {
    "cluster_name": "prod-us1-b",
    "status_phase": "Running",
    "pod_count": 39
  },
  {
    "cluster_name": "prod-eu1-a",
    "status_phase": "Pending",
    "pod_count": 13
  },
  {
    "cluster_name": "prod-eu1-a",
    "status_phase": "Unknown",
    "pod_count": 13
  },
  {
    "cluster_name": "prod-us1-a",
    "status_phase": "Pending",
    "pod_count": 13
  },
  {
    "cluster_name": "prod-us1-a",
    "status_phase": "Unknown",
    "pod_count": 13
  },
  {
    "cluster_name": "prod-us1-b",
    "status_phase": "Pending",
    "pod_count": 13
  },
  {
    "cluster_name": "prod-us1-b",
    "status_phase": "Unknown",
    "pod_count": 13
  }
]
```
