---
name: Public DDSQL - Pending or Unknown Kubernetes Pods
description: Generate a public DDSQL query that finds Kubernetes scheduling pressure by service
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `k8s.pods` that finds pending or unknown pods.

Return `cluster_name`, `namespace`, `COALESCE(tags->'service', namespace, 'unknown') AS service`, `status_phase`, and `COUNT(*) AS pod_count`. Filter `status_phase` to `Pending` or `Unknown`. Group by all non-aggregated expressions, order by `pod_count DESC, cluster_name, namespace, service, status_phase`, and paginate with `OFFSET 0 LIMIT 100`.

# Solution

SELECT cluster_name, namespace, COALESCE(tags->'service', namespace, 'unknown') AS service, status_phase, COUNT(*) AS pod_count FROM k8s.pods WHERE status_phase IN ('Pending', 'Unknown') GROUP BY cluster_name, namespace, COALESCE(tags->'service', namespace, 'unknown'), status_phase ORDER BY pod_count DESC, cluster_name, namespace, service, status_phase OFFSET 0 LIMIT 100
# Expected Result

```json
[
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "api-gateway",
    "service": "api-gateway",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "auth",
    "service": "auth-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "billing",
    "service": "billing-worker",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "cart",
    "service": "cart-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "catalog",
    "service": "catalog-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "checkout",
    "service": "checkout-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "checkout-ui",
    "service": "checkout-ui",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "checkout-ui",
    "service": "checkout-ui",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "feed",
    "service": "feed-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "fraud-scorer",
    "service": "fraud-scorer",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "inventory",
    "service": "inventory-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "ledger",
    "service": "ledger-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "notification",
    "service": "notification-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "order",
    "service": "order-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "payment",
    "service": "payment-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "pricing",
    "service": "pricing-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "profile",
    "service": "profile",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "recommendation",
    "service": "recommendation-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "report-generator",
    "service": "report-generator",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "review",
    "service": "review-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "search",
    "service": "search",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "session",
    "service": "session-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "shipping",
    "service": "shipping-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "web-storefront",
    "service": "web-storefront",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-eu1-a",
    "namespace": "wishlist",
    "service": "wishlist-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "api-gateway",
    "service": "api-gateway",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "auth",
    "service": "auth-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "billing",
    "service": "billing",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "cart",
    "service": "cart-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "catalog",
    "service": "catalog",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "checkout",
    "service": "checkout-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "checkout-ui",
    "service": "checkout-ui",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "email",
    "service": "email-worker",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "feed",
    "service": "feed-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "fraud-scorer",
    "service": "fraud-scorer",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "fulfillment",
    "service": "fulfillment-worker",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "notification",
    "service": "notification",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "notification",
    "service": "notification-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "order",
    "service": "order",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "payment",
    "service": "payment-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "pricing",
    "service": "pricing-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "profile",
    "service": "profile",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "recommendation",
    "service": "recommendation-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "report-generator",
    "service": "report-generator",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "review",
    "service": "review",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "shipping",
    "service": "shipping",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "web-storefront",
    "service": "web-storefront",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "wishlist",
    "service": "wishlist-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-a",
    "namespace": "worker-indexer",
    "service": "worker-indexer",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "api-gateway",
    "service": "api-gateway",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "api-gateway",
    "service": "api-gateway",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "auth",
    "service": "auth-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "billing",
    "service": "billing-worker",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "checkout-ui",
    "service": "checkout-ui",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "edge-proxy",
    "service": "edge-proxy",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "email",
    "service": "email-worker",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "feed",
    "service": "feed-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "fulfillment",
    "service": "fulfillment-worker",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "inventory",
    "service": "inventory-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "ledger",
    "service": "ledger",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "notification",
    "service": "notification-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "order",
    "service": "order-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "payment",
    "service": "payment",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "pricing",
    "service": "pricing-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "profile",
    "service": "profile-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "recommendation",
    "service": "recommendation-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "report-generator",
    "service": "report-generator",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "review",
    "service": "review-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "search",
    "service": "search-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "session",
    "service": "session-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "shipping",
    "service": "shipping-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "web-storefront",
    "service": "web-storefront",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "wishlist",
    "service": "wishlist-service",
    "status_phase": "Pending",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "wishlist",
    "service": "wishlist-service",
    "status_phase": "Unknown",
    "pod_count": 1
  },
  {
    "cluster_name": "prod-us1-b",
    "namespace": "worker-indexer",
    "service": "worker-indexer",
    "status_phase": "Unknown",
    "pod_count": 1
  }
]
```
