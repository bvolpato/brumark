---
name: Datadog Metrics - Staging HTTP Request Rate by Service
description: Generate a Datadog metric query for staging http request rate by service
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `trace.http.request.hits`, restricted to staging scopes, grouped by `service`, converted to a rate, with a five-minute average rollup.

# Solution

sum:trace.http.request.hits{env:staging} by {service}.as_rate().rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "service": "catalog-service"
    },
    "points": [
      [
        0,
        7.05
      ],
      [
        300,
        7.55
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
        5.55
      ],
      [
        300,
        6.05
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
        8.55
      ],
      [
        300,
        9.05
      ]
    ]
  }
]
```
