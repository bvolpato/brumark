---
name: Datadog Metrics - Production Network Ingress Rate by Host
description: Generate a Datadog metric query for production network ingress rate by host
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `system.net.bytes_rcvd`, restricted to production scopes, grouped by `host`, converted to a rate, with a five-minute average rollup.

# Solution

sum:system.net.bytes_rcvd{env:prod} by {host}.as_rate().rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "host": "api-gateway-host-0"
    },
    "points": [
      [
        0,
        406.66666666666663
      ],
      [
        300,
        423.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "api-gateway-host-1"
    },
    "points": [
      [
        0,
        413.3333333333333
      ],
      [
        300,
        430.0
      ]
    ]
  },
  {
    "tags": {
      "host": "api-gateway-host-2"
    },
    "points": [
      [
        0,
        420.0
      ],
      [
        300,
        436.6666666666667
      ]
    ]
  },
  {
    "tags": {
      "host": "auth-service-host-0"
    },
    "points": [
      [
        0,
        356.66666666666663
      ],
      [
        300,
        373.33333333333337
      ]
    ]
  },
  {
    "tags": {
      "host": "auth-service-host-1"
    },
    "points": [
      [
        0,
        363.33333333333337
      ],
      [
        300,
        380.0
      ]
    ]
  },
  {
    "tags": {
      "host": "auth-service-host-2"
    },
    "points": [
      [
        0,
        370.0
      ],
      [
        300,
        386.66666666666663
      ]
    ]
  },
  {
    "tags": {
      "host": "checkout-service-host-0"
    },
    "points": [
      [
        0,
        390.0
      ],
      [
        300,
        406.66666666666663
      ]
    ]
  },
  {
    "tags": {
      "host": "checkout-service-host-1"
    },
    "points": [
      [
        0,
        396.66666666666663
      ],
      [
        300,
        413.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "checkout-service-host-2"
    },
    "points": [
      [
        0,
        403.33333333333337
      ],
      [
        300,
        420.0
      ]
    ]
  },
  {
    "tags": {
      "host": "feed-service-host-0"
    },
    "points": [
      [
        0,
        373.33333333333337
      ],
      [
        300,
        390.0
      ]
    ]
  },
  {
    "tags": {
      "host": "feed-service-host-1"
    },
    "points": [
      [
        0,
        380.0
      ],
      [
        300,
        396.66666666666663
      ]
    ]
  },
  {
    "tags": {
      "host": "feed-service-host-2"
    },
    "points": [
      [
        0,
        386.66666666666663
      ],
      [
        300,
        403.33333333333337
      ]
    ]
  },
  {
    "tags": {
      "host": "inventory-service-host-0"
    },
    "points": [
      [
        0,
        473.3333333333333
      ],
      [
        300,
        490.0
      ]
    ]
  },
  {
    "tags": {
      "host": "inventory-service-host-1"
    },
    "points": [
      [
        0,
        480.0
      ],
      [
        300,
        496.6666666666667
      ]
    ]
  },
  {
    "tags": {
      "host": "inventory-service-host-2"
    },
    "points": [
      [
        0,
        486.6666666666667
      ],
      [
        300,
        503.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "notification-service-host-0"
    },
    "points": [
      [
        0,
        490.0
      ],
      [
        300,
        506.6666666666667
      ]
    ]
  },
  {
    "tags": {
      "host": "notification-service-host-1"
    },
    "points": [
      [
        0,
        496.6666666666667
      ],
      [
        300,
        513.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "notification-service-host-2"
    },
    "points": [
      [
        0,
        503.3333333333333
      ],
      [
        300,
        520.0
      ]
    ]
  },
  {
    "tags": {
      "host": "payment-service-host-0"
    },
    "points": [
      [
        0,
        523.3333333333333
      ],
      [
        300,
        540.0
      ]
    ]
  },
  {
    "tags": {
      "host": "payment-service-host-1"
    },
    "points": [
      [
        0,
        530.0
      ],
      [
        300,
        546.6666666666667
      ]
    ]
  },
  {
    "tags": {
      "host": "payment-service-host-2"
    },
    "points": [
      [
        0,
        536.6666666666667
      ],
      [
        300,
        553.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "pricing-service-host-0"
    },
    "points": [
      [
        0,
        456.6666666666667
      ],
      [
        300,
        473.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "pricing-service-host-1"
    },
    "points": [
      [
        0,
        463.3333333333333
      ],
      [
        300,
        480.0
      ]
    ]
  },
  {
    "tags": {
      "host": "pricing-service-host-2"
    },
    "points": [
      [
        0,
        470.0
      ],
      [
        300,
        486.6666666666667
      ]
    ]
  },
  {
    "tags": {
      "host": "recommendation-service-host-0"
    },
    "points": [
      [
        0,
        440.0
      ],
      [
        300,
        456.6666666666667
      ]
    ]
  },
  {
    "tags": {
      "host": "recommendation-service-host-1"
    },
    "points": [
      [
        0,
        446.6666666666667
      ],
      [
        300,
        463.3333333333333
      ]
    ]
  },
  {
    "tags": {
      "host": "recommendation-service-host-2"
    },
    "points": [
      [
        0,
        453.3333333333333
      ],
      [
        300,
        470.0
      ]
    ]
  }
]
```
