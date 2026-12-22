---
name: Datadog Metrics - Production Network Ingress by Datacenter
description: Generate a Datadog metric query for production network ingress by datacenter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `system.net.bytes_rcvd`, restricted to production scopes, grouped by `datacenter`, with a five-minute sum rollup.

# Solution

sum:system.net.bytes_rcvd{env:prod} by {datacenter}.rollup(sum, 300)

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
        1251000.0
      ],
      [
        300,
        1296000.0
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
        1206000.0
      ],
      [
        300,
        1251000.0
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
        1116000.0
      ],
      [
        300,
        1161000.0
      ]
    ]
  }
]
```
