---
name: Datadog Metrics - Staging Kubernetes Memory by Service
description: Generate a Datadog metric query for staging kubernetes memory by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `kubernetes.memory.usage_pct`, restricted to staging scopes, grouped by `service`, with a five-minute maximum rollup.

# Solution

max:kubernetes.memory.usage_pct{env:staging} by {service}.rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "service": "catalog-service"
    },
    "points": [
      [
        0,
        0.525
      ],
      [
        300,
        0.55
      ]
    ]
  },
  {
    "tags": {
      "service": "email-worker"
    },
    "points": [
      [
        0,
        0.45
      ],
      [
        300,
        0.475
      ]
    ]
  },
  {
    "tags": {
      "service": "ledger-service"
    },
    "points": [
      [
        0,
        0.6
      ],
      [
        300,
        0.625
      ]
    ]
  }
]
```
