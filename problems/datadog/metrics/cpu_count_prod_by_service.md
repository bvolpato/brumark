---
name: Datadog Metrics - Production CPU Series Count by Service
description: Generate a Datadog metric query for production cpu series count by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for counted `system.cpu.user`, restricted to production scopes with a service tag, grouped by `service`, with a five-minute sum rollup.

# Solution

count:system.cpu.user{env:prod,service:*} by {service}.rollup(sum, 300)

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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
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
        30.0
      ],
      [
        300,
        30.0
      ]
    ]
  }
]
```
