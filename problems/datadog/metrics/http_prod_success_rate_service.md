---
name: Datadog Metrics - Production HTTP Success Rate by Service
description: Generate a Datadog metric query for production http success rate by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `trace.http.request.hits`, restricted to production scopes with `status_code:200`, grouped by `service`, converted to a rate, with a five-minute average rollup.

# Solution

sum:trace.http.request.hits{env:prod,status_code:200} by {service}.as_rate().rollup(avg, 300)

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
        5.75
      ],
      [
        300,
        6.0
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
        5.3
      ],
      [
        300,
        5.55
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
        5.6
      ],
      [
        300,
        5.85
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
        5.45
      ],
      [
        300,
        5.7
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
        6.35
      ],
      [
        300,
        6.6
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
        6.5
      ],
      [
        300,
        6.75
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
        6.8
      ],
      [
        300,
        7.05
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
        6.2
      ],
      [
        300,
        6.45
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
        6.05
      ],
      [
        300,
        6.3
      ]
    ]
  }
]
```
