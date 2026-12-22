---
name: Datadog Metrics - Kubernetes Restart Rollup by Deployment and Namespace
description: Generate a Datadog Kubernetes restart query with deployment and namespace cohorts
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query that sums `kubernetes.containers.restarts`, restricted to production scopes with a `service` tag, grouped by `kube_deployment` and `kube_namespace`, with a five-minute sum rollup.

# Solution

sum:kubernetes.containers.restarts{env:prod,service:*} by {kube_deployment,kube_namespace}.rollup(sum, 300)
# Expected Result

```json
[
  {
    "tags": {
      "kube_deployment": "api-gateway-deployment",
      "kube_namespace": "api-gateway"
    },
    "points": [
      [
        0,
        23.0
      ],
      [
        300,
        25.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "auth-service-deployment",
      "kube_namespace": "auth"
    },
    "points": [
      [
        0,
        29.0
      ],
      [
        300,
        25.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "checkout-service-deployment",
      "kube_namespace": "checkout"
    },
    "points": [
      [
        0,
        25.0
      ],
      [
        300,
        27.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "feed-service-deployment",
      "kube_namespace": "feed"
    },
    "points": [
      [
        0,
        27.0
      ],
      [
        300,
        29.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "inventory-service-deployment",
      "kube_namespace": "inventory"
    },
    "points": [
      [
        0,
        27.0
      ],
      [
        300,
        29.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "notification-service-deployment",
      "kube_namespace": "notification"
    },
    "points": [
      [
        0,
        25.0
      ],
      [
        300,
        27.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "payment-service-deployment",
      "kube_namespace": "payment"
    },
    "points": [
      [
        0,
        21.0
      ],
      [
        300,
        23.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "pricing-service-deployment",
      "kube_namespace": "pricing"
    },
    "points": [
      [
        0,
        29.0
      ],
      [
        300,
        25.0
      ]
    ]
  },
  {
    "tags": {
      "kube_deployment": "recommendation-service-deployment",
      "kube_namespace": "recommendation"
    },
    "points": [
      [
        0,
        25.0
      ],
      [
        300,
        21.0
      ]
    ]
  }
]
```
