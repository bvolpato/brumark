---
name: Datadog Metrics - Production Peak CPU by Service
description: Generate a Datadog metric query for production peak cpu by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `system.cpu.user`, restricted to production scopes with a `service` tag, grouped by `service`, with a five-minute maximum rollup.

# Solution

max:system.cpu.user{env:prod,service:*} by {service}.rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "service": "api-gateway"
    },
    "points": [
      [
        0,
        33.0
      ],
      [
        300,
        38.0
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service"
    },
    "points": [
      [
        0,
        27.0
      ],
      [
        300,
        32.0
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service"
    },
    "points": [
      [
        0,
        31.0
      ],
      [
        300,
        36.0
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service"
    },
    "points": [
      [
        0,
        29.0
      ],
      [
        300,
        34.0
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service"
    },
    "points": [
      [
        0,
        41.0
      ],
      [
        300,
        46.0
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service"
    },
    "points": [
      [
        0,
        43.0
      ],
      [
        300,
        48.0
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service"
    },
    "points": [
      [
        0,
        47.0
      ],
      [
        300,
        52.0
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service"
    },
    "points": [
      [
        0,
        39.0
      ],
      [
        300,
        44.0
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service"
    },
    "points": [
      [
        0,
        37.0
      ],
      [
        300,
        42.0
      ]
    ]
  }
]
```
