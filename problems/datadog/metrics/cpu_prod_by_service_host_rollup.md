---
name: Datadog Metrics - Production CPU by Service and Host Rollup
description: Generate a Datadog CPU query with production scoping and five-minute rollup
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query for average `system.cpu.user`, restricted to production scopes with a `service` tag, grouped by `service` and `host`, with a five-minute average rollup.

# Solution

avg:system.cpu.user{env:prod,service:*} by {service,host}.rollup(avg, 300)
# Expected Result

```json
[
  {
    "tags": {
      "service": "api-gateway",
      "host": "api-gateway-host-0"
    },
    "points": [
      [
        0,
        22.5
      ],
      [
        300,
        27.5
      ]
    ]
  },
  {
    "tags": {
      "service": "api-gateway",
      "host": "api-gateway-host-1"
    },
    "points": [
      [
        0,
        25.5
      ],
      [
        300,
        30.5
      ]
    ]
  },
  {
    "tags": {
      "service": "api-gateway",
      "host": "api-gateway-host-2"
    },
    "points": [
      [
        0,
        28.5
      ],
      [
        300,
        33.5
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "host": "auth-service-host-0"
    },
    "points": [
      [
        0,
        16.5
      ],
      [
        300,
        21.5
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "host": "auth-service-host-1"
    },
    "points": [
      [
        0,
        19.5
      ],
      [
        300,
        24.5
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "host": "auth-service-host-2"
    },
    "points": [
      [
        0,
        22.5
      ],
      [
        300,
        27.5
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "host": "checkout-service-host-0"
    },
    "points": [
      [
        0,
        20.5
      ],
      [
        300,
        25.5
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "host": "checkout-service-host-1"
    },
    "points": [
      [
        0,
        23.5
      ],
      [
        300,
        28.5
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "host": "checkout-service-host-2"
    },
    "points": [
      [
        0,
        26.5
      ],
      [
        300,
        31.5
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "host": "feed-service-host-0"
    },
    "points": [
      [
        0,
        18.5
      ],
      [
        300,
        23.5
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "host": "feed-service-host-1"
    },
    "points": [
      [
        0,
        21.5
      ],
      [
        300,
        26.5
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "host": "feed-service-host-2"
    },
    "points": [
      [
        0,
        24.5
      ],
      [
        300,
        29.5
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "host": "inventory-service-host-0"
    },
    "points": [
      [
        0,
        30.5
      ],
      [
        300,
        35.5
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "host": "inventory-service-host-1"
    },
    "points": [
      [
        0,
        33.5
      ],
      [
        300,
        38.5
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "host": "inventory-service-host-2"
    },
    "points": [
      [
        0,
        36.5
      ],
      [
        300,
        41.5
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "host": "notification-service-host-0"
    },
    "points": [
      [
        0,
        32.5
      ],
      [
        300,
        37.5
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "host": "notification-service-host-1"
    },
    "points": [
      [
        0,
        35.5
      ],
      [
        300,
        40.5
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "host": "notification-service-host-2"
    },
    "points": [
      [
        0,
        38.5
      ],
      [
        300,
        43.5
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "host": "payment-service-host-0"
    },
    "points": [
      [
        0,
        36.5
      ],
      [
        300,
        41.5
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "host": "payment-service-host-1"
    },
    "points": [
      [
        0,
        39.5
      ],
      [
        300,
        44.5
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "host": "payment-service-host-2"
    },
    "points": [
      [
        0,
        42.5
      ],
      [
        300,
        47.5
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "host": "pricing-service-host-0"
    },
    "points": [
      [
        0,
        28.5
      ],
      [
        300,
        33.5
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "host": "pricing-service-host-1"
    },
    "points": [
      [
        0,
        31.5
      ],
      [
        300,
        36.5
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "host": "pricing-service-host-2"
    },
    "points": [
      [
        0,
        34.5
      ],
      [
        300,
        39.5
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "host": "recommendation-service-host-0"
    },
    "points": [
      [
        0,
        26.5
      ],
      [
        300,
        31.5
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "host": "recommendation-service-host-1"
    },
    "points": [
      [
        0,
        29.5
      ],
      [
        300,
        34.5
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "host": "recommendation-service-host-2"
    },
    "points": [
      [
        0,
        32.5
      ],
      [
        300,
        37.5
      ]
    ]
  }
]
```
