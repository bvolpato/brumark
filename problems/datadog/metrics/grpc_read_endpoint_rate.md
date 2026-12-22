---
name: Datadog Metrics - gRPC Read Endpoint Rate by Service
description: Generate a Datadog metric query for grpc read endpoint rate by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `trace.grpc.server.hits`, restricted to endpoint `read`, grouped by `service`, converted to a rate, with a five-minute maximum rollup.

# Solution

sum:trace.grpc.server.hits{endpoint:read} by {service}.as_rate().rollup(max, 300)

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
        2.533333333333333
      ],
      [
        300,
        3.033333333333333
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
        1.9333333333333333
      ],
      [
        300,
        2.433333333333333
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
        2.7333333333333334
      ],
      [
        300,
        3.2333333333333334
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
        2.3333333333333335
      ],
      [
        300,
        2.8333333333333335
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
        1.7333333333333334
      ],
      [
        300,
        2.2333333333333334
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
        2.1333333333333333
      ],
      [
        300,
        2.6333333333333333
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
        3.3333333333333335
      ],
      [
        300,
        3.8333333333333335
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
        3.7333333333333334
      ],
      [
        300,
        4.233333333333333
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
        3.533333333333333
      ],
      [
        300,
        4.033333333333333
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
        3.933333333333333
      ],
      [
        300,
        4.433333333333334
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
        3.1333333333333333
      ],
      [
        300,
        3.6333333333333333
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
        2.933333333333333
      ],
      [
        300,
        3.433333333333333
      ]
    ]
  }
]
```
