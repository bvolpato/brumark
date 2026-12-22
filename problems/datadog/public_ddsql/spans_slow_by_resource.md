---
name: Public DDSQL - Slow Spans by Resource
description: Generate a public DDSQL spans query for slow resource cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.spans(...)` that counts slow spans by resource over last hour. Call `dd.spans` with `columns => ARRAY['timestamp','service','@duration','resource_name']`, `filter => 'service:*'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL, resource_name VARCHAR)`. Return `resource_name`, `COUNT(*) AS slow_spans`, and `APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY "@duration") AS p95_duration_ns`. Require non-null service and duration at least `150000000`. Group by resource, order by `slow_spans DESC, resource_name`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT resource_name, COUNT(*) AS slow_spans, APPROX_PERCENTILE(0.95) WITHIN GROUP (ORDER BY "@duration") AS p95_duration_ns FROM dd.spans(columns => ARRAY['timestamp','service','@duration','resource_name'], filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL, resource_name VARCHAR) WHERE service IS NOT NULL AND "@duration" >= 150000000 GROUP BY resource_name ORDER BY slow_spans DESC, resource_name OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "resource_name": "POST /checkout",
    "slow_spans": 64,
    "p95_duration_ns": 223000000.0
  },
  {
    "resource_name": "POST /search",
    "slow_spans": 63,
    "p95_duration_ns": 232000000.0
  },
  {
    "resource_name": "GET /health",
    "slow_spans": 43,
    "p95_duration_ns": 205000000.0
  },
  {
    "resource_name": "GET /items",
    "slow_spans": 41,
    "p95_duration_ns": 214000000.0
  }
]
```
