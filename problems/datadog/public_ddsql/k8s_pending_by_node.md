---
name: Public DDSQL - Pending Kubernetes Pods by Node
description: Generate a public DDSQL query for Kubernetes scheduling pressure by node
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that finds nodes with pending or unknown pods.

Return `cluster_name`, `node_name`, and `COUNT(*) AS blocked_pods`. Require `status_phase IN ('Pending', 'Unknown')`. Group by `cluster_name, node_name`, retain groups with at least `2` blocked pods, order by `blocked_pods DESC, cluster_name, node_name`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT cluster_name, node_name, COUNT(*) AS blocked_pods FROM k8s.pods WHERE status_phase IN ('Pending', 'Unknown') GROUP BY cluster_name, node_name HAVING COUNT(*) >= 2 ORDER BY blocked_pods DESC, cluster_name, node_name OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "cluster_name": "prod-eu1-a",
    "node_name": "node-02",
    "blocked_pods": 9
  },
  {
    "cluster_name": "prod-eu1-a",
    "node_name": "node-05",
    "blocked_pods": 9
  },
  {
    "cluster_name": "prod-us1-a",
    "node_name": "node-00",
    "blocked_pods": 9
  },
  {
    "cluster_name": "prod-us1-a",
    "node_name": "node-03",
    "blocked_pods": 9
  },
  {
    "cluster_name": "prod-us1-b",
    "node_name": "node-04",
    "blocked_pods": 9
  },
  {
    "cluster_name": "prod-us1-b",
    "node_name": "node-07",
    "blocked_pods": 9
  },
  {
    "cluster_name": "prod-eu1-a",
    "node_name": "node-08",
    "blocked_pods": 8
  },
  {
    "cluster_name": "prod-us1-a",
    "node_name": "node-06",
    "blocked_pods": 8
  },
  {
    "cluster_name": "prod-us1-b",
    "node_name": "node-01",
    "blocked_pods": 8
  }
]
```
