---
name: Public DDSQL - Error Spans by Service and Resource
description: Generate a public DDSQL spans query for service-resource errors
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.spans(...)` that counts error spans by service and resource over last hour. Call `dd.spans` with `columns => ARRAY['timestamp','service','status','resource_name']`, `filter => 'service:*'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, status VARCHAR, resource_name VARCHAR)`. Return `service`, `resource_name`, and `COUNT(*) AS error_spans`. Require non-null service and `status = 'error'`. Group by service and resource, order by `error_spans DESC, service, resource_name`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT service, resource_name, COUNT(*) AS error_spans FROM dd.spans(columns => ARRAY['timestamp','service','status','resource_name'], filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, status VARCHAR, resource_name VARCHAR) WHERE service IS NOT NULL AND status = 'error' GROUP BY service, resource_name ORDER BY error_spans DESC, service, resource_name OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "service": "api-gateway",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "api-gateway",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "api-gateway",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "auth-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "auth-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "billing-worker",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "billing-worker",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "cart-service",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "cart-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "cart-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "catalog-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "catalog-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "catalog-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "checkout-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "checkout-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "checkout-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "checkout-ui",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "checkout-ui",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "edge-proxy",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "edge-proxy",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "edge-proxy",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "email-worker",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "email-worker",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "feed-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "feed-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "fraud-scorer",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "fraud-scorer",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "fraud-scorer",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "fulfillment-worker",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "fulfillment-worker",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "fulfillment-worker",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "inventory-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "inventory-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "ledger-service",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "ledger-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "ledger-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "notification-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "notification-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "order-service",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "order-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "order-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "payment-service",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "payment-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "payment-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "pricing-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "pricing-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  },
  {
    "service": "profile-service",
    "resource_name": "GET /health",
    "error_spans": 1
  },
  {
    "service": "profile-service",
    "resource_name": "POST /search",
    "error_spans": 1
  },
  {
    "service": "recommendation-service",
    "resource_name": "GET /items",
    "error_spans": 1
  },
  {
    "service": "recommendation-service",
    "resource_name": "POST /checkout",
    "error_spans": 1
  }
]
```
