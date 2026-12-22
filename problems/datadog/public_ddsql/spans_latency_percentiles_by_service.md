---
name: Public DDSQL - Span Latency Percentiles by Service
description: Generate a public DDSQL span query for service latency percentiles
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.spans(...)` that computes service latency percentiles over last hour.

Call `dd.spans` with `columns => ARRAY['timestamp','service','@duration']`, `filter => 'service:*'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL)`. Return `service`, duration `APPROX_PERCENTILE` values for `0.50`, `0.95`, and `0.99` aliased as `p50_duration_ns`, `p95_duration_ns`, and `p99_duration_ns`, then `COUNT(*) AS span_count`. Exclude null services, group by service, order by `p95_duration_ns DESC, service`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT service, APPROX_PERCENTILE(0.50) WITHIN GROUP (ORDER BY "@duration") AS p50_duration_ns, APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY "@duration") AS p95_duration_ns, APPROX_PERCENTILE(0.99) WITHIN GROUP (ORDER BY "@duration") AS p99_duration_ns, COUNT(*) AS span_count FROM dd.spans(columns => ARRAY['timestamp','service','@duration'], filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL) WHERE service IS NOT NULL GROUP BY service ORDER BY p95_duration_ns DESC, service OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "service": "api-gateway",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "auth-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "billing-worker",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "cart-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "feed-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "fraud-scorer",
    "p50_duration_ns": 142000000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "fulfillment-worker",
    "p50_duration_ns": 133000000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "notification-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "payment-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "recommendation-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "review-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "search-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "session-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "shipping-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 224349999.999,
    "p99_duration_ns": 230469999.999,
    "span_count": 18
  },
  {
    "service": "catalog-service",
    "p50_duration_ns": 124000000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "checkout-ui",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "edge-proxy",
    "p50_duration_ns": 137500000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "email-worker",
    "p50_duration_ns": 137500000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "ledger-service",
    "p50_duration_ns": 142000000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "wishlist-service",
    "p50_duration_ns": 124000000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "worker-indexer",
    "p50_duration_ns": 124000000.0,
    "p95_duration_ns": 216699999.999,
    "p99_duration_ns": 228939999.999,
    "span_count": 18
  },
  {
    "service": "checkout-service",
    "p50_duration_ns": 133000000.0,
    "p95_duration_ns": 215349999.999,
    "p99_duration_ns": 221469999.999,
    "span_count": 18
  },
  {
    "service": "inventory-service",
    "p50_duration_ns": 119500000.0,
    "p95_duration_ns": 215349999.999,
    "p99_duration_ns": 221469999.999,
    "span_count": 18
  },
  {
    "service": "order-service",
    "p50_duration_ns": 133000000.0,
    "p95_duration_ns": 215349999.999,
    "p99_duration_ns": 221469999.999,
    "span_count": 18
  },
  {
    "service": "pricing-service",
    "p50_duration_ns": 128500000.0,
    "p95_duration_ns": 207699999.999,
    "p99_duration_ns": 219939999.999,
    "span_count": 18
  },
  {
    "service": "profile-service",
    "p50_duration_ns": 115000000.0,
    "p95_duration_ns": 207699999.999,
    "p99_duration_ns": 219939999.999,
    "span_count": 18
  },
  {
    "service": "report-generator",
    "p50_duration_ns": 115000000.0,
    "p95_duration_ns": 207699999.999,
    "p99_duration_ns": 219939999.999,
    "span_count": 18
  },
  {
    "service": "web-storefront",
    "p50_duration_ns": 133000000.0,
    "p95_duration_ns": 207699999.999,
    "p99_duration_ns": 219939999.999,
    "span_count": 18
  }
]
```
