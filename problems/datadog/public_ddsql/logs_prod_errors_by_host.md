---
name: Public DDSQL - Production Error Logs by Host
description: Generate a public DDSQL logs query for host-level error hotspots
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.logs(...)` that counts production error logs by host over last hour. Call `dd.logs` with `columns => ARRAY['timestamp','service','status','env','host']`, `filter => 'status:error'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, status VARCHAR, env VARCHAR, host VARCHAR)`. Return `host`, `COUNT(*) AS error_logs`, and `COUNT(DISTINCT service) AS affected_services`. Require `env = 'prod'`. Group by host, order by `error_logs DESC, host`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT host, COUNT(*) AS error_logs, COUNT(DISTINCT service) AS affected_services FROM dd.logs(columns => ARRAY['timestamp','service','status','env','host'], filter => 'status:error', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, status VARCHAR, env VARCHAR, host VARCHAR) WHERE env = 'prod' GROUP BY host ORDER BY error_logs DESC, host OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "host": "cart-service-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "checkout-service-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "checkout-ui-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "feed-service-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "ledger-service-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "order-service-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "payment-service-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "pricing-service-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "profile-service-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "recommendation-service-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "review-service-host-1",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "search-service-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "wishlist-service-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "worker-indexer-host-2",
    "error_logs": 4,
    "affected_services": 1
  },
  {
    "host": "api-gateway-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "api-gateway-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "api-gateway-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "auth-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "auth-service-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "auth-service-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "billing-worker-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "billing-worker-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "billing-worker-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "cart-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "catalog-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "catalog-service-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "catalog-service-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "checkout-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "checkout-ui-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "edge-proxy-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "edge-proxy-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "edge-proxy-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "email-worker-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "email-worker-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "email-worker-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "feed-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "fraud-scorer-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "fraud-scorer-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "fraud-scorer-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "fulfillment-worker-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "fulfillment-worker-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "fulfillment-worker-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "inventory-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "inventory-service-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "inventory-service-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "ledger-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "notification-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "notification-service-host-1",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "notification-service-host-2",
    "error_logs": 3,
    "affected_services": 1
  },
  {
    "host": "order-service-host-0",
    "error_logs": 3,
    "affected_services": 1
  }
]
```
