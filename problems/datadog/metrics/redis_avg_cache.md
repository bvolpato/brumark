---
name: Datadog Metrics - Redis Memory by Cache
description: Generate a Datadog metric query for redis memory by cache
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for average `redis.mem.used`, restricted to production scopes, grouped by `cache`, with a five-minute average rollup.

# Solution

avg:redis.mem.used{env:prod} by {cache}.rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "cache": "redis-cache-0"
    },
    "points": [
      [
        0,
        104500000.0
      ],
      [
        300,
        109500000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-1"
    },
    "points": [
      [
        0,
        124500000.0
      ],
      [
        300,
        129500000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-2"
    },
    "points": [
      [
        0,
        144500000.0
      ],
      [
        300,
        149500000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-3"
    },
    "points": [
      [
        0,
        164500000.0
      ],
      [
        300,
        169500000.0
      ]
    ]
  }
]
```
