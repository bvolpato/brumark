---
name: Datadog Metrics - Production gRPC Rate by Datacenter
description: Generate a Datadog metric query for production grpc rate by datacenter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `trace.grpc.server.hits`, restricted to production scopes, grouped by `datacenter`, converted to a rate, with a five-minute average rollup.

# Solution

sum:trace.grpc.server.hits{env:prod} by {datacenter}.as_rate().rollup(avg, 300)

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
        26.4
      ],
      [
        300,
        30.9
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
        24.6
      ],
      [
        300,
        29.1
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
        21.0
      ],
      [
        300,
        25.5
      ]
    ]
  }
]
```
