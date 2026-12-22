---
name: Datadog Metrics - Canary Kubernetes Restarts by Service
description: Generate a Datadog metric query for canary kubernetes restarts by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `kubernetes.containers.restarts`, restricted to service tags ending in `-canary`, grouped by `service`, with a five-minute maximum rollup.

# Solution

max:kubernetes.containers.restarts{service:*-canary} by {service}.rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "service": "api-gateway-canary"
    },
    "points": [
      [
        0,
        5.0
      ],
      [
        300,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "service": "email-worker-canary"
    },
    "points": [
      [
        0,
        5.0
      ],
      [
        300,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service-canary"
    },
    "points": [
      [
        0,
        5.0
      ],
      [
        300,
        5.0
      ]
    ]
  }
]
```
