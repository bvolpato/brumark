---
name: Datadog Metrics - gRPC Hits by Service Rollup
description: Generate a Datadog metric query for grpc hits by service rollup
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `trace.grpc.server.hits`, restricted to scopes with a service tag, grouped by `service`, with a five-minute sum rollup.

# Solution

sum:trace.grpc.server.hits{service:*} by {service}.rollup(sum, 300)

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
        2100.0
      ],
      [
        300,
        2550.0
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
        1560.0
      ],
      [
        300,
        2010.0
      ]
    ]
  },
  {
    "tags": {
      "service": "catalog-service"
    },
    "points": [
      [
        0,
        2280.0
      ],
      [
        300,
        2730.0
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
        1920.0
      ],
      [
        300,
        2370.0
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
        1380.0
      ],
      [
        300,
        1830.0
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
        1740.0
      ],
      [
        300,
        2190.0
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
        2820.0
      ],
      [
        300,
        3270.0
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
        3180.0
      ],
      [
        300,
        3630.0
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
        3000.0
      ],
      [
        300,
        3450.0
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
        3360.0
      ],
      [
        300,
        3810.0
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
        2640.0
      ],
      [
        300,
        3090.0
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
        2460.0
      ],
      [
        300,
        2910.0
      ]
    ]
  }
]
```
