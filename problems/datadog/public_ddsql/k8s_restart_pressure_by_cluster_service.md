---
name: Public DDSQL - Kubernetes Restart Pressure by Cluster and Service
description: Generate a public DDSQL query for Kubernetes restart pressure cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that finds Kubernetes restart pressure by cluster and service.

Define `service` as `COALESCE(tags->'service', namespace, 'unknown')`. Return `cluster_name`, `namespace`, `service`, `SUM(restart_count) AS total_restarts`, and `COUNT(*) AS affected_pods`. Require `restart_count > 0`. Group by all non-aggregated expressions, retain groups with at least `10` total restarts, order by `total_restarts DESC, cluster_name, namespace, service`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT cluster_name, namespace, COALESCE(tags->'service', namespace, 'unknown') AS service, SUM(restart_count) AS total_restarts, COUNT(*) AS affected_pods FROM k8s.pods WHERE restart_count > 0 GROUP BY cluster_name, namespace, COALESCE(tags->'service', namespace, 'unknown') HAVING SUM(restart_count) >= 10 ORDER BY total_restarts DESC, cluster_name, namespace, service OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "checkout-ui",
    "service": "checkout-ui",
    "total_restarts": 23,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "session",
    "service": "session-service",
    "total_restarts": 23,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "catalog",
    "service": "catalog-service",
    "total_restarts": 19,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "shipping",
    "service": "shipping-service",
    "total_restarts": 19,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "web-storefront",
    "service": "web-storefront",
    "total_restarts": 17,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "ledger",
    "service": "ledger-service",
    "total_restarts": 17,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "report-generator",
    "service": "report-generator",
    "total_restarts": 16,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "auth",
    "service": "auth-service",
    "total_restarts": 16,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "ledger",
    "service": "ledger-service",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "order",
    "service": "order-service",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "recommendation",
    "service": "recommendation-service",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "billing",
    "service": "billing-worker",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "feed",
    "service": "feed-service",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "pricing",
    "service": "pricing-service",
    "total_restarts": 15,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "email",
    "service": "email-worker",
    "total_restarts": 14,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "feed",
    "service": "feed-service",
    "total_restarts": 14,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "wishlist",
    "service": "wishlist-service",
    "total_restarts": 14,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "total_restarts": 14,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "inventory",
    "service": "inventory-service",
    "total_restarts": 13,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "notification",
    "service": "notification-service",
    "total_restarts": 13,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "checkout",
    "service": "checkout-service",
    "total_restarts": 13,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "web-storefront",
    "service": "web-storefront",
    "total_restarts": 13,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "fraud-scorer",
    "service": "fraud-scorer",
    "total_restarts": 13,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "recommendation",
    "service": "recommendation-service",
    "total_restarts": 13,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "wishlist",
    "service": "wishlist-service",
    "total_restarts": 13,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "api-gateway",
    "service": "api-gateway",
    "total_restarts": 12,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "cart",
    "service": "cart-service",
    "total_restarts": 12,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "worker-indexer",
    "service": "worker-indexer",
    "total_restarts": 12,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "fraud-scorer",
    "service": "fraud-scorer",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "fulfillment",
    "service": "fulfillment-worker",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "order",
    "service": "order-service",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "billing",
    "service": "billing-worker",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "feed",
    "service": "feed-service",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "catalog",
    "service": "catalog-service",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "total_restarts": 11,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "checkout",
    "service": "checkout-service",
    "total_restarts": 10,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "cart",
    "service": "cart",
    "total_restarts": 10,
    "affected_pods": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "checkout",
    "service": "checkout",
    "total_restarts": 10,
    "affected_pods": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "fulfillment",
    "service": "fulfillment-worker",
    "total_restarts": 10,
    "affected_pods": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "inventory",
    "service": "inventory-service",
    "total_restarts": 10,
    "affected_pods": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "payment",
    "service": "payment-service",
    "total_restarts": 10,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "profile",
    "service": "profile",
    "total_restarts": 10,
    "affected_pods": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "worker-indexer",
    "service": "worker-indexer",
    "total_restarts": 10,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "api-gateway",
    "service": "api-gateway",
    "total_restarts": 10,
    "affected_pods": 3
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "checkout-ui",
    "service": "checkout-ui",
    "total_restarts": 10,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "email",
    "service": "email-worker",
    "total_restarts": 10,
    "affected_pods": 2
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "payment",
    "service": "payment-service",
    "total_restarts": 10,
    "affected_pods": 1
  }
]
```
