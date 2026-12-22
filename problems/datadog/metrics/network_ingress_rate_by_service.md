---
name: Datadog Metrics - Production Network Ingress Rate by Service
description: Generate a Datadog network ingress query with rate conversion and rollup
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query that sums `system.net.bytes_rcvd`, restricted to production scopes with a `service` tag, grouped by `service`, converted to a rate, with a five-minute average rollup.

# Solution

sum:system.net.bytes_rcvd{env:prod,service:*} by {service}.as_rate().rollup(avg, 300)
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
        1240.0
      ],
      [
        300,
        1290.0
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
        1090.0
      ],
      [
        300,
        1140.0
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
        1190.0
      ],
      [
        300,
        1240.0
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
        1140.0
      ],
      [
        300,
        1190.0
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
        1440.0
      ],
      [
        300,
        1490.0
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
        1490.0
      ],
      [
        300,
        1540.0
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
        1590.0
      ],
      [
        300,
        1640.0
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
        1390.0
      ],
      [
        300,
        1440.0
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
        1340.0
      ],
      [
        300,
        1390.0
      ]
    ]
  }
]
```
