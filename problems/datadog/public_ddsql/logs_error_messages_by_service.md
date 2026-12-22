---
name: Public DDSQL - Production Error Log Messages by Service
description: Generate a public DDSQL table-function query that clusters production errors
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.logs(...)` that clusters production error messages by service over last hour.

Call `dd.logs` with `columns => ARRAY['timestamp','service','status','env','message']`, `filter => 'status:error'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, status VARCHAR, env VARCHAR, message VARCHAR)`. Return `service`, `message`, and `COUNT(*) AS error_logs`. Require non-null service and `env = 'prod'`. Group by `service, message`, retain groups with at least `2` errors, order by `error_logs DESC, service, message`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT service, message, COUNT(*) AS error_logs FROM dd.logs(columns => ARRAY['timestamp','service','status','env','message'], filter => 'status:error', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, status VARCHAR, env VARCHAR, message VARCHAR) WHERE service IS NOT NULL AND env = 'prod' GROUP BY service, message HAVING COUNT(*) >= 2 ORDER BY error_logs DESC, service, message OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "service": "api-gateway",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "api-gateway",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "api-gateway",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "auth-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "auth-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "auth-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "billing-worker",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "billing-worker",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "billing-worker",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "cart-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "cart-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "cart-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "catalog-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "catalog-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "catalog-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "checkout-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "checkout-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "checkout-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "checkout-ui",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "checkout-ui",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "checkout-ui",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "edge-proxy",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "edge-proxy",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "edge-proxy",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "email-worker",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "email-worker",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "email-worker",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "feed-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "feed-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "feed-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "fraud-scorer",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "fraud-scorer",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "fraud-scorer",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "fulfillment-worker",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "fulfillment-worker",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "fulfillment-worker",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "inventory-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "inventory-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "inventory-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "ledger-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "ledger-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "ledger-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "notification-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "notification-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "notification-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "order-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "order-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  },
  {
    "service": "order-service",
    "message": "request timed out",
    "error_logs": 3
  },
  {
    "service": "payment-service",
    "message": "database connection pool exhausted",
    "error_logs": 3
  },
  {
    "service": "payment-service",
    "message": "received 503 from upstream",
    "error_logs": 3
  }
]
```
