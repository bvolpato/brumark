---
name: Datadog Metrics - Production CPU by Datacenter
description: Generate a Datadog metric query for production cpu by datacenter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `system.cpu.user`, restricted to production scopes, grouped by `datacenter`, with a five-minute sum rollup.

# Solution

sum:system.cpu.user{env:prod} by {datacenter}.rollup(sum, 300)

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
        2835.0
      ],
      [
        300,
        3285.0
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
        2655.0
      ],
      [
        300,
        3105.0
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
        2295.0
      ],
      [
        300,
        2745.0
      ]
    ]
  }
]
```
