---
name: Datadog Metrics - Production HTTP 5xx Rate by Service and Endpoint
description: Generate a Datadog HTTP error-rate query with service and endpoint cohorts
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query that sums `trace.http.request.hits`, restricted to production scopes with `status_code` tags beginning with `5`, grouped by `service` and `endpoint`, converted to a rate, with a five-minute average rollup.

# Solution

sum:trace.http.request.hits{env:prod,status_code:5*} by {service,endpoint}.as_rate().rollup(avg, 300)
# Expected Result

```json
[
  {
    "tags": {
      "service": "api-gateway",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.31666666666666665
      ],
      [
        300,
        0.4
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.16666666666666666
      ],
      [
        300,
        0.25
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.26666666666666666
      ],
      [
        300,
        0.35
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.21666666666666665
      ],
      [
        300,
        0.3
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.5166666666666667
      ],
      [
        300,
        0.6
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.5666666666666667
      ],
      [
        300,
        0.65
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.6666666666666666
      ],
      [
        300,
        0.75
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.4666666666666667
      ],
      [
        300,
        0.55
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        0.4166666666666667
      ],
      [
        300,
        0.5
      ]
    ]
  },
  {
    "tags": {
      "service": "api-gateway",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.3333333333333333
      ],
      [
        300,
        0.4166666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.18333333333333332
      ],
      [
        300,
        0.26666666666666666
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.2833333333333333
      ],
      [
        300,
        0.36666666666666664
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.23333333333333334
      ],
      [
        300,
        0.31666666666666665
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.5333333333333334
      ],
      [
        300,
        0.6166666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.5833333333333334
      ],
      [
        300,
        0.6666666666666666
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.6833333333333333
      ],
      [
        300,
        0.7666666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.4833333333333334
      ],
      [
        300,
        0.5666666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        0.4333333333333334
      ],
      [
        300,
        0.5166666666666667
      ]
    ]
  },
  {
    "tags": {
      "service": "api-gateway",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.35
      ],
      [
        300,
        0.4333333333333334
      ]
    ]
  },
  {
    "tags": {
      "service": "auth-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.2
      ],
      [
        300,
        0.2833333333333333
      ]
    ]
  },
  {
    "tags": {
      "service": "checkout-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.3
      ],
      [
        300,
        0.38333333333333336
      ]
    ]
  },
  {
    "tags": {
      "service": "feed-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.25
      ],
      [
        300,
        0.3333333333333333
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.55
      ],
      [
        300,
        0.6333333333333333
      ]
    ]
  },
  {
    "tags": {
      "service": "notification-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.6
      ],
      [
        300,
        0.6833333333333333
      ]
    ]
  },
  {
    "tags": {
      "service": "payment-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.7
      ],
      [
        300,
        0.7833333333333334
      ]
    ]
  },
  {
    "tags": {
      "service": "pricing-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.5
      ],
      [
        300,
        0.5833333333333334
      ]
    ]
  },
  {
    "tags": {
      "service": "recommendation-service",
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        0.45
      ],
      [
        300,
        0.5333333333333334
      ]
    ]
  }
]
```
