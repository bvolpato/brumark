---
name: Datadog Metrics - Production Kubernetes Memory by Cluster and Service
description: Generate a Datadog metric query for production kubernetes memory by cluster and service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for average `kubernetes.memory.usage_pct`, restricted to production scopes, grouped by `cluster` and `service`, with a five-minute maximum rollup.

# Solution

avg:kubernetes.memory.usage_pct{env:prod} by {cluster,service}.rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "cluster": "prod-eu1-a",
      "service": "feed-service"
    },
    "points": [
      [
        0,
        0.44
      ],
      [
        300,
        0.465
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-eu1-a",
      "service": "inventory-service"
    },
    "points": [
      [
        0,
        0.5299999999999999
      ],
      [
        300,
        0.555
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-eu1-a",
      "service": "payment-service"
    },
    "points": [
      [
        0,
        0.5750000000000001
      ],
      [
        300,
        0.6
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "service": "checkout-service"
    },
    "points": [
      [
        0,
        0.455
      ],
      [
        300,
        0.48
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "service": "notification-service"
    },
    "points": [
      [
        0,
        0.545
      ],
      [
        300,
        0.57
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "service": "recommendation-service"
    },
    "points": [
      [
        0,
        0.5
      ],
      [
        300,
        0.525
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "service": "api-gateway"
    },
    "points": [
      [
        0,
        0.47
      ],
      [
        300,
        0.49500000000000005
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "service": "auth-service"
    },
    "points": [
      [
        0,
        0.425
      ],
      [
        300,
        0.45
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "service": "pricing-service"
    },
    "points": [
      [
        0,
        0.515
      ],
      [
        300,
        0.54
      ]
    ]
  }
]
```
