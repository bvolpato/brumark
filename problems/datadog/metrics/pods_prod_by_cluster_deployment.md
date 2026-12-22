---
name: Datadog Metrics - Production Running Pods by Cluster and Deployment
description: Generate a Datadog metric query for production running pods by cluster and deployment
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `kubernetes.pods.running`, restricted to production scopes, grouped by `cluster` and `kube_deployment`, with a five-minute average rollup.

# Solution

sum:kubernetes.pods.running{env:prod} by {cluster,kube_deployment}.rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "api-gateway-deployment"
    },
    "points": [
      [
        0,
        6.8
      ],
      [
        300,
        7.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "auth-service-deployment"
    },
    "points": [
      [
        0,
        3.8
      ],
      [
        300,
        4.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "checkout-service-deployment"
    },
    "points": [
      [
        0,
        5.8
      ],
      [
        300,
        6.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "feed-service-deployment"
    },
    "points": [
      [
        0,
        4.8
      ],
      [
        300,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "inventory-service-deployment"
    },
    "points": [
      [
        0,
        5.8
      ],
      [
        300,
        6.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "notification-service-deployment"
    },
    "points": [
      [
        0,
        6.8
      ],
      [
        300,
        7.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "payment-service-deployment"
    },
    "points": [
      [
        0,
        3.8
      ],
      [
        300,
        4.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "pricing-service-deployment"
    },
    "points": [
      [
        0,
        4.8
      ],
      [
        300,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-a",
      "kube_deployment": "recommendation-service-deployment"
    },
    "points": [
      [
        0,
        3.8
      ],
      [
        300,
        4.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "api-gateway-deployment"
    },
    "points": [
      [
        0,
        7.8
      ],
      [
        300,
        8.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "auth-service-deployment"
    },
    "points": [
      [
        0,
        4.8
      ],
      [
        300,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "checkout-service-deployment"
    },
    "points": [
      [
        0,
        6.8
      ],
      [
        300,
        7.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "feed-service-deployment"
    },
    "points": [
      [
        0,
        5.8
      ],
      [
        300,
        6.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "inventory-service-deployment"
    },
    "points": [
      [
        0,
        6.8
      ],
      [
        300,
        7.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "notification-service-deployment"
    },
    "points": [
      [
        0,
        7.8
      ],
      [
        300,
        8.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "payment-service-deployment"
    },
    "points": [
      [
        0,
        4.8
      ],
      [
        300,
        5.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "pricing-service-deployment"
    },
    "points": [
      [
        0,
        5.8
      ],
      [
        300,
        6.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b",
      "kube_deployment": "recommendation-service-deployment"
    },
    "points": [
      [
        0,
        4.8
      ],
      [
        300,
        5.0
      ]
    ]
  }
]
```
