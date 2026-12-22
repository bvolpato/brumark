---
name: Datadog Metrics - Production gRPC Rate by Service and Endpoint Rollup
description: Generate a Datadog gRPC request-rate query with endpoint grouping and rollup
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query that sums `trace.grpc.server.hits`, restricted to production scopes with a `service` tag, grouped by `service` and `endpoint`, converted to a rate, with a five-minute average rollup.

# Solution

sum:trace.grpc.server.hits{env:prod,service:*} by {service,endpoint}.as_rate().rollup(avg, 300)
# Expected Result

```json
[
  {
    "tags": {
      "service": "api-gateway",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        2.0
      ],
      [
        300,
        2.5
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        1.4
      ],
      [
        300,
        1.9
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        1.8
      ],
      [
        300,
        2.3
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        1.6
      ],
      [
        300,
        2.1
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        2.8
      ],
      [
        300,
        3.3
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        3.0
      ],
      [
        300,
        3.5
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        3.4
      ],
      [
        300,
        3.9
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        2.6
      ],
      [
        300,
        3.1
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "endpoint": "create"
    },
    "points": [
      [
        0,
        2.4
      ],
      [
        300,
        2.9
      ]
    ]
  },
  {
    "tags": {
      "service": "api-gateway",
      "endpoint": "read"
    },
    "points": [
      [
        0,
        2.333333333333333
      ],
      [
        300,
        2.833333333333333
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "endpoint": "read"
    },
    "points": [
      [
        0,
        1.7333333333333332
      ],
      [
        300,
        2.2333333333333334
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "endpoint": "read"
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
      "service": "feed-service",
      "endpoint": "read"
    },
    "points": [
      [
        0,
        1.9333333333333331
      ],
      [
        300,
        2.433333333333333
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "endpoint": "read"
    },
    "points": [
      [
        0,
        3.1333333333333333
      ],
      [
        300,
        3.6333333333333337
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "endpoint": "read"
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
      "service": "payment-service",
      "endpoint": "read"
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
      "service": "pricing-service",
      "endpoint": "read"
    },
    "points": [
      [
        0,
        2.933333333333333
      ],
      [
        300,
        3.4333333333333336
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "endpoint": "read"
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
      "service": "api-gateway",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        2.666666666666667
      ],
      [
        300,
        3.166666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        2.066666666666667
      ],
      [
        300,
        2.566666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        2.466666666666667
      ],
      [
        300,
        2.966666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        2.2666666666666666
      ],
      [
        300,
        2.7666666666666666
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        3.4666666666666663
      ],
      [
        300,
        3.9666666666666663
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        3.6666666666666665
      ],
      [
        300,
        4.166666666666666
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        4.066666666666666
      ],
      [
        300,
        4.566666666666666
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        3.2666666666666666
      ],
      [
        300,
        3.7666666666666666
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "endpoint": "update"
    },
    "points": [
      [
        0,
        3.066666666666667
      ],
      [
        300,
        3.5666666666666664
      ]
    ]
  }
]
```
