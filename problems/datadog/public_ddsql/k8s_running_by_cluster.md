---
name: Public DDSQL - Running Kubernetes Pods by Cluster
description: Generate a public DDSQL query for Kubernetes running-pod capacity
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that counts running pods by cluster. Return `cluster_name` and `COUNT(*) AS running_pods`. Require `status_phase = 'Running'`. Group by `cluster_name`, order by `running_pods DESC, cluster_name`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT cluster_name, COUNT(*) AS running_pods FROM k8s.pods WHERE status_phase = 'Running' GROUP BY cluster_name ORDER BY running_pods DESC, cluster_name OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "cluster_name": "prod-us1-a",
    "running_pods": 40
  },
  {
    "cluster_name": "prod-eu1-a",
    "running_pods": 39
  },
  {
    "cluster_name": "prod-us1-b",
    "running_pods": 39
  }
]
```
