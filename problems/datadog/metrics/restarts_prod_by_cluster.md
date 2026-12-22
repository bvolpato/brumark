---
name: Datadog Metrics - Production Kubernetes Restarts by Cluster
description: Generate a Datadog metric query for production kubernetes restarts by cluster
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `kubernetes.containers.restarts`, restricted to production scopes, grouped by `cluster`, with a five-minute sum rollup.

# Solution

sum:kubernetes.containers.restarts{env:prod} by {cluster}.rollup(sum, 300)

# Expected Result

```json
[
  {
    "tags": {
      "cluster": "prod-us1-a"
    },
    "points": [
      [
        0,
        117.0
      ],
      [
        300,
        114.0
      ]
    ]
  },
  {
    "tags": {
      "cluster": "prod-us1-b"
    },
    "points": [
      [
        0,
        114.0
      ],
      [
        300,
        117.0
      ]
    ]
  }
]
```
