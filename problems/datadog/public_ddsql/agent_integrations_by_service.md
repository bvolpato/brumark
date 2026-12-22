---
name: Public DDSQL - Agent Integration Coverage by Service
description: Generate a public DDSQL query for Agent check coverage by service
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `dd.datadog_agent_integrations` that counts checks by service. Return `service` and `COUNT(*) AS integration_count`. Group by `service`, order by `integration_count DESC, service`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT service, COUNT(*) AS integration_count FROM dd.datadog_agent_integrations GROUP BY service ORDER BY integration_count DESC, service OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "service": "api-gateway",
    "integration_count": 3
  },
  {
    "service": "auth-service",
    "integration_count": 3
  },
  {
    "service": "billing-worker",
    "integration_count": 3
  },
  {
    "service": "cart-service",
    "integration_count": 3
  },
  {
    "service": "catalog-service",
    "integration_count": 3
  },
  {
    "service": "checkout-service",
    "integration_count": 3
  },
  {
    "service": "checkout-ui",
    "integration_count": 3
  },
  {
    "service": "edge-proxy",
    "integration_count": 3
  },
  {
    "service": "email-worker",
    "integration_count": 3
  },
  {
    "service": "feed-service",
    "integration_count": 3
  },
  {
    "service": "fraud-scorer",
    "integration_count": 3
  },
  {
    "service": "fulfillment-worker",
    "integration_count": 3
  },
  {
    "service": "inventory-service",
    "integration_count": 3
  },
  {
    "service": "ledger-service",
    "integration_count": 3
  },
  {
    "service": "notification-service",
    "integration_count": 3
  },
  {
    "service": "order-service",
    "integration_count": 3
  },
  {
    "service": "payment-service",
    "integration_count": 3
  },
  {
    "service": "pricing-service",
    "integration_count": 3
  },
  {
    "service": "profile-service",
    "integration_count": 3
  },
  {
    "service": "recommendation-service",
    "integration_count": 3
  },
  {
    "service": "report-generator",
    "integration_count": 3
  },
  {
    "service": "review-service",
    "integration_count": 3
  },
  {
    "service": "search-service",
    "integration_count": 3
  },
  {
    "service": "session-service",
    "integration_count": 3
  },
  {
    "service": "shipping-service",
    "integration_count": 3
  },
  {
    "service": "web-storefront",
    "integration_count": 3
  },
  {
    "service": "wishlist-service",
    "integration_count": 3
  },
  {
    "service": "worker-indexer",
    "integration_count": 3
  }
]
```
