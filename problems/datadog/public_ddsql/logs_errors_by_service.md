---
name: Public DDSQL - Error Logs by Service
description: Generate a public DDSQL table-function query that counts error logs by service
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.logs(...)` that counts error logs by service over last hour.

Call `dd.logs` with `columns => ARRAY['timestamp','service','status']`, `filter => 'status:error'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, status VARCHAR)`. Return `service` and `COUNT(*) AS error_logs`, exclude null services, group by service, order by `error_logs DESC, service`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT service, COUNT(*) AS error_logs FROM dd.logs(columns => ARRAY['timestamp','service','status'], filter => 'status:error', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, status VARCHAR) WHERE service IS NOT NULL GROUP BY service ORDER BY error_logs DESC, service OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "service": "api-gateway",
    "error_logs": 11
  },
  {
    "service": "auth-service",
    "error_logs": 11
  },
  {
    "service": "billing-worker",
    "error_logs": 11
  },
  {
    "service": "catalog-service",
    "error_logs": 11
  },
  {
    "service": "edge-proxy",
    "error_logs": 11
  },
  {
    "service": "email-worker",
    "error_logs": 11
  },
  {
    "service": "fraud-scorer",
    "error_logs": 11
  },
  {
    "service": "fulfillment-worker",
    "error_logs": 11
  },
  {
    "service": "inventory-service",
    "error_logs": 11
  },
  {
    "service": "notification-service",
    "error_logs": 11
  },
  {
    "service": "report-generator",
    "error_logs": 11
  },
  {
    "service": "session-service",
    "error_logs": 11
  },
  {
    "service": "shipping-service",
    "error_logs": 11
  },
  {
    "service": "web-storefront",
    "error_logs": 11
  },
  {
    "service": "cart-service",
    "error_logs": 10
  },
  {
    "service": "checkout-service",
    "error_logs": 10
  },
  {
    "service": "checkout-ui",
    "error_logs": 10
  },
  {
    "service": "feed-service",
    "error_logs": 10
  },
  {
    "service": "ledger-service",
    "error_logs": 10
  },
  {
    "service": "order-service",
    "error_logs": 10
  },
  {
    "service": "payment-service",
    "error_logs": 10
  },
  {
    "service": "pricing-service",
    "error_logs": 10
  },
  {
    "service": "profile-service",
    "error_logs": 10
  },
  {
    "service": "recommendation-service",
    "error_logs": 10
  },
  {
    "service": "review-service",
    "error_logs": 10
  },
  {
    "service": "search-service",
    "error_logs": 10
  },
  {
    "service": "wishlist-service",
    "error_logs": 10
  },
  {
    "service": "worker-indexer",
    "error_logs": 10
  }
]
```
