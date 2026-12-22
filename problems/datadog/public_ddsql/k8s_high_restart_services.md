---
name: Public DDSQL - High Restart Kubernetes Services
description: Generate a public DDSQL query for Kubernetes service restart hotspots
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that identifies service restart hotspots. Define `service` as `COALESCE(tags->'service', namespace, 'unknown')`. Return `service`, `SUM(restart_count) AS total_restarts`, and `COUNT(*) AS pod_count`. Group by same service expression, retain groups with at least `20` restarts, order by `total_restarts DESC, service`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT COALESCE(tags->'service', namespace, 'unknown') AS service, SUM(restart_count) AS total_restarts, COUNT(*) AS pod_count FROM k8s.pods GROUP BY COALESCE(tags->'service', namespace, 'unknown') HAVING SUM(restart_count) >= 20 ORDER BY total_restarts DESC, service OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "service": "edge-proxy",
    "total_restarts": 40,
    "pod_count": 7
  },
  {
    "service": "feed-service",
    "total_restarts": 40,
    "pod_count": 7
  },
  {
    "service": "ledger-service",
    "total_restarts": 40,
    "pod_count": 6
  },
  {
    "service": "checkout-ui",
    "total_restarts": 39,
    "pod_count": 7
  },
  {
    "service": "session-service",
    "total_restarts": 37,
    "pod_count": 5
  },
  {
    "service": "catalog-service",
    "total_restarts": 36,
    "pod_count": 6
  },
  {
    "service": "web-storefront",
    "total_restarts": 36,
    "pod_count": 7
  },
  {
    "service": "recommendation-service",
    "total_restarts": 34,
    "pod_count": 6
  },
  {
    "service": "wishlist-service",
    "total_restarts": 34,
    "pod_count": 7
  },
  {
    "service": "fraud-scorer",
    "total_restarts": 33,
    "pod_count": 7
  },
  {
    "service": "order-service",
    "total_restarts": 33,
    "pod_count": 6
  },
  {
    "service": "pricing-service",
    "total_restarts": 32,
    "pod_count": 5
  },
  {
    "service": "email-worker",
    "total_restarts": 31,
    "pod_count": 6
  },
  {
    "service": "auth-service",
    "total_restarts": 30,
    "pod_count": 7
  },
  {
    "service": "report-generator",
    "total_restarts": 30,
    "pod_count": 7
  },
  {
    "service": "checkout-service",
    "total_restarts": 29,
    "pod_count": 6
  },
  {
    "service": "fulfillment-worker",
    "total_restarts": 29,
    "pod_count": 5
  },
  {
    "service": "inventory-service",
    "total_restarts": 29,
    "pod_count": 5
  },
  {
    "service": "shipping-service",
    "total_restarts": 29,
    "pod_count": 6
  },
  {
    "service": "api-gateway",
    "total_restarts": 27,
    "pod_count": 7
  },
  {
    "service": "billing-worker",
    "total_restarts": 27,
    "pod_count": 5
  },
  {
    "service": "payment-service",
    "total_restarts": 27,
    "pod_count": 6
  },
  {
    "service": "worker-indexer",
    "total_restarts": 27,
    "pod_count": 7
  },
  {
    "service": "notification-service",
    "total_restarts": 26,
    "pod_count": 5
  },
  {
    "service": "cart-service",
    "total_restarts": 25,
    "pod_count": 6
  },
  {
    "service": "review-service",
    "total_restarts": 23,
    "pod_count": 5
  },
  {
    "service": "search-service",
    "total_restarts": 21,
    "pod_count": 5
  }
]
```
