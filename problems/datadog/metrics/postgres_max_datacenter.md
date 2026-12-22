---
name: Datadog Metrics - PostgreSQL Replication Delay by Datacenter
description: Generate a Datadog metric query for postgresql replication delay by datacenter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `postgresql.replication_delay`, restricted to production scopes, grouped by `datacenter`, with a five-minute maximum rollup.

# Solution

max:postgresql.replication_delay{env:prod} by {datacenter}.rollup(max, 300)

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
        38.0
      ],
      [
        300,
        48.0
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
        49.0
      ],
      [
        300,
        59.0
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
        27.0
      ],
      [
        300,
        37.0
      ]
    ]
  }
]
```
