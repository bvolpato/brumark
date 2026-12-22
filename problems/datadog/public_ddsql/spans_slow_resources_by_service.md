---
name: Public DDSQL - Slow Span Resources by Service
description: Generate a public DDSQL span query for slow production resource cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.spans(...)` that finds slow production span resources over last hour.

Call `dd.spans` with `columns => ARRAY['timestamp','service','@duration','env','resource_name']`, `filter => 'service:*'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL, env VARCHAR, resource_name VARCHAR)`. Return `service`, `resource_name`, `APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY "@duration") AS p95_duration_ns`, and `COUNT(*) AS slow_spans`. Require non-null service, `env = 'prod'`, and `"@duration" >= 100000000`. Group by `service, resource_name`, order by `p95_duration_ns DESC, slow_spans DESC, service, resource_name`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT service, resource_name, APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY "@duration") AS p95_duration_ns, COUNT(*) AS slow_spans FROM dd.spans(columns => ARRAY['timestamp','service','@duration','env','resource_name'], filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL, env VARCHAR, resource_name VARCHAR) WHERE service IS NOT NULL AND env = 'prod' AND "@duration" >= 100000000 GROUP BY service, resource_name ORDER BY p95_duration_ns DESC, slow_spans DESC, service, resource_name OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "service": "fraud-scorer",
    "resource_name": "POST /search",
    "p95_duration_ns": 230200000.0,
    "slow_spans": 2
  },
  {
    "service": "worker-indexer",
    "resource_name": "POST /search",
    "p95_duration_ns": 230200000.0,
    "slow_spans": 2
  },
  {
    "service": "catalog-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 228400000.0,
    "slow_spans": 2
  },
  {
    "service": "edge-proxy",
    "resource_name": "POST /search",
    "p95_duration_ns": 228399999.999,
    "slow_spans": 3
  },
  {
    "service": "email-worker",
    "resource_name": "POST /search",
    "p95_duration_ns": 228399999.999,
    "slow_spans": 3
  },
  {
    "service": "ledger-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 228399999.999,
    "slow_spans": 3
  },
  {
    "service": "notification-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 228399999.999,
    "slow_spans": 3
  },
  {
    "service": "recommendation-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 228399999.999,
    "slow_spans": 3
  },
  {
    "service": "billing-worker",
    "resource_name": "POST /search",
    "p95_duration_ns": 226600000.0,
    "slow_spans": 2
  },
  {
    "service": "payment-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 226600000.0,
    "slow_spans": 2
  },
  {
    "service": "shipping-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 226600000.0,
    "slow_spans": 2
  },
  {
    "service": "api-gateway",
    "resource_name": "POST /search",
    "p95_duration_ns": 226599999.999,
    "slow_spans": 4
  },
  {
    "service": "cart-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 226599999.999,
    "slow_spans": 4
  },
  {
    "service": "checkout-ui",
    "resource_name": "POST /search",
    "p95_duration_ns": 226599999.999,
    "slow_spans": 4
  },
  {
    "service": "feed-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 224799999.999,
    "slow_spans": 3
  },
  {
    "service": "review-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 224799999.999,
    "slow_spans": 3
  },
  {
    "service": "search-service",
    "resource_name": "POST /search",
    "p95_duration_ns": 224799999.999,
    "slow_spans": 3
  },
  {
    "service": "checkout-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 221200000.0,
    "slow_spans": 2
  },
  {
    "service": "order-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 221200000.0,
    "slow_spans": 2
  },
  {
    "service": "profile-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 221200000.0,
    "slow_spans": 2
  },
  {
    "service": "report-generator",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 219400000.0,
    "slow_spans": 2
  },
  {
    "service": "fulfillment-worker",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 219399999.999,
    "slow_spans": 3
  },
  {
    "service": "pricing-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 219399999.999,
    "slow_spans": 3
  },
  {
    "service": "shipping-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 219399999.999,
    "slow_spans": 3
  },
  {
    "service": "web-storefront",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 219399999.999,
    "slow_spans": 3
  },
  {
    "service": "api-gateway",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217600000.0,
    "slow_spans": 2
  },
  {
    "service": "cart-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217600000.0,
    "slow_spans": 2
  },
  {
    "service": "search-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217600000.0,
    "slow_spans": 2
  },
  {
    "service": "auth-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217599999.999,
    "slow_spans": 4
  },
  {
    "service": "billing-worker",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217599999.999,
    "slow_spans": 4
  },
  {
    "service": "payment-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217599999.999,
    "slow_spans": 4
  },
  {
    "service": "session-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 217599999.999,
    "slow_spans": 4
  },
  {
    "service": "notification-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 215799999.999,
    "slow_spans": 3
  },
  {
    "service": "recommendation-service",
    "resource_name": "POST /checkout",
    "p95_duration_ns": 215799999.999,
    "slow_spans": 3
  },
  {
    "service": "catalog-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 212200000.0,
    "slow_spans": 2
  },
  {
    "service": "ledger-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 212200000.0,
    "slow_spans": 2
  },
  {
    "service": "wishlist-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 210400000.0,
    "slow_spans": 2
  },
  {
    "service": "checkout-ui",
    "resource_name": "GET /items",
    "p95_duration_ns": 210399999.999,
    "slow_spans": 3
  },
  {
    "service": "edge-proxy",
    "resource_name": "GET /items",
    "p95_duration_ns": 210399999.999,
    "slow_spans": 3
  },
  {
    "service": "email-worker",
    "resource_name": "GET /items",
    "p95_duration_ns": 210399999.999,
    "slow_spans": 3
  },
  {
    "service": "fraud-scorer",
    "resource_name": "GET /items",
    "p95_duration_ns": 210399999.999,
    "slow_spans": 3
  },
  {
    "service": "search-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 210399999.999,
    "slow_spans": 3
  },
  {
    "service": "auth-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 208600000.0,
    "slow_spans": 2
  },
  {
    "service": "payment-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 208600000.0,
    "slow_spans": 2
  },
  {
    "service": "recommendation-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 208600000.0,
    "slow_spans": 2
  },
  {
    "service": "session-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 208600000.0,
    "slow_spans": 2
  },
  {
    "service": "api-gateway",
    "resource_name": "GET /items",
    "p95_duration_ns": 208599999.999,
    "slow_spans": 4
  },
  {
    "service": "cart-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 208599999.999,
    "slow_spans": 4
  },
  {
    "service": "inventory-service",
    "resource_name": "GET /items",
    "p95_duration_ns": 208599999.999,
    "slow_spans": 4
  },
  {
    "service": "fulfillment-worker",
    "resource_name": "GET /items",
    "p95_duration_ns": 206799999.999,
    "slow_spans": 3
  }
]
```
