---
name: Datadog Metrics - Redis Memory by Datacenter
description: Generate a Datadog metric query for redis memory by datacenter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `redis.mem.used`, restricted to production scopes, grouped by `datacenter`, with a five-minute maximum rollup.

# Solution

sum:redis.mem.used{env:prod} by {datacenter}.rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "datacenter": "eu1.prod.example"
    },
    "points": [
      [
        0,
        293000000.0
      ],
      [
        300,
        303000000.0
      ]
    ]
  },
  {
    "tags": {
      "datacenter": "us1.prod.example"
    },
    "points": [
      [
        0,
        546000000.0
      ],
      [
        300,
        566000000.0
      ]
    ]
  },
  {
    "tags": {
      "datacenter": "us3.prod.example"
    },
    "points": [
      [
        0,
        253000000.0
      ],
      [
        300,
        263000000.0
      ]
    ]
  }
]
```
