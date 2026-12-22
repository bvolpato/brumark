---
name: Public DDSQL - Kubernetes Restarts by Namespace
description: Generate a public DDSQL query for Kubernetes restart pressure
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that summarizes restarts by namespace. Return `namespace`, `SUM(restart_count) AS total_restarts`, and `COUNT(*) AS pod_count`. Group by `namespace`, retain groups with at least `20` restarts, order by `total_restarts DESC, namespace`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT namespace, SUM(restart_count) AS total_restarts, COUNT(*) AS pod_count FROM k8s.pods GROUP BY namespace HAVING SUM(restart_count) >= 20 ORDER BY total_restarts DESC, namespace OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "namespace": "billing",
    "total_restarts": 43,
    "pod_count": 7
  },
  {
    "namespace": "ledger",
    "total_restarts": 43,
    "pod_count": 7
  },
  {
    "namespace": "edge-proxy",
    "total_restarts": 40,
    "pod_count": 7
  },
  {
    "namespace": "feed",
    "total_restarts": 40,
    "pod_count": 7
  },
  {
    "namespace": "fulfillment",
    "total_restarts": 40,
    "pod_count": 7
  },
  {
    "namespace": "checkout",
    "total_restarts": 39,
    "pod_count": 7
  },
  {
    "namespace": "checkout-ui",
    "total_restarts": 39,
    "pod_count": 7
  },
  {
    "namespace": "session",
    "total_restarts": 39,
    "pod_count": 7
  },
  {
    "namespace": "catalog",
    "total_restarts": 37,
    "pod_count": 7
  },
  {
    "namespace": "order",
    "total_restarts": 37,
    "pod_count": 7
  },
  {
    "namespace": "shipping",
    "total_restarts": 37,
    "pod_count": 7
  },
  {
    "namespace": "recommendation",
    "total_restarts": 36,
    "pod_count": 7
  },
  {
    "namespace": "web-storefront",
    "total_restarts": 36,
    "pod_count": 7
  },
  {
    "namespace": "cart",
    "total_restarts": 35,
    "pod_count": 7
  },
  {
    "namespace": "pricing",
    "total_restarts": 35,
    "pod_count": 7
  },
  {
    "namespace": "inventory",
    "total_restarts": 34,
    "pod_count": 7
  },
  {
    "namespace": "wishlist",
    "total_restarts": 34,
    "pod_count": 7
  },
  {
    "namespace": "fraud-scorer",
    "total_restarts": 33,
    "pod_count": 7
  },
  {
    "namespace": "notification",
    "total_restarts": 33,
    "pod_count": 7
  },
  {
    "namespace": "email",
    "total_restarts": 31,
    "pod_count": 7
  },
  {
    "namespace": "payment",
    "total_restarts": 31,
    "pod_count": 7
  },
  {
    "namespace": "profile",
    "total_restarts": 31,
    "pod_count": 7
  },
  {
    "namespace": "auth",
    "total_restarts": 30,
    "pod_count": 7
  },
  {
    "namespace": "report-generator",
    "total_restarts": 30,
    "pod_count": 7
  },
  {
    "namespace": "search",
    "total_restarts": 30,
    "pod_count": 7
  },
  {
    "namespace": "api-gateway",
    "total_restarts": 27,
    "pod_count": 7
  },
  {
    "namespace": "review",
    "total_restarts": 27,
    "pod_count": 7
  },
  {
    "namespace": "worker-indexer",
    "total_restarts": 27,
    "pod_count": 7
  }
]
```
