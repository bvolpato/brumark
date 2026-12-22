---
name: Datadog Metrics - Canary Pods Running by Service
description: Generate a Datadog metric query using a wildcard service filter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query that sums `kubernetes.pods.running`, restricted to service tags ending in `-canary`, grouped by `service`.

# Solution

sum:kubernetes.pods.running{service:*-canary} by {service}
# Expected Result

```json
[
  {
    "tags": {
      "service": "api-gateway-canary"
    },
    "points": [
      [
        0,
        13.0
      ],
      [
        60,
        15.0
      ],
      [
        120,
        17.0
      ],
      [
        180,
        13.0
      ],
      [
        240,
        15.0
      ],
      [
        300,
        17.0
      ],
      [
        360,
        13.0
      ],
      [
        420,
        15.0
      ],
      [
        480,
        17.0
      ],
      [
        540,
        13.0
      ]
    ]
  },
  {
    "tags": {
      "service": "email-worker-canary"
    },
    "points": [
      [
        0,
        5.0
      ],
      [
        60,
        7.0
      ],
      [
        120,
        9.0
      ],
      [
        180,
        5.0
      ],
      [
        240,
        7.0
      ],
      [
        300,
        9.0
      ],
      [
        360,
        5.0
      ],
      [
        420,
        7.0
      ],
      [
        480,
        9.0
      ],
      [
        540,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "service": "inventory-service-canary"
    },
    "points": [
      [
        0,
        11.0
      ],
      [
        60,
        13.0
      ],
      [
        120,
        15.0
      ],
      [
        180,
        11.0
      ],
      [
        240,
        13.0
      ],
      [
        300,
        15.0
      ],
      [
        360,
        11.0
      ],
      [
        420,
        13.0
      ],
      [
        480,
        15.0
      ],
      [
        540,
        11.0
      ]
    ]
  }
]
```
