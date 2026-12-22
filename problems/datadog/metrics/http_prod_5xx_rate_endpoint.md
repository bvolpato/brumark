---
name: Datadog Metrics - Production HTTP 5xx Rate by Endpoint
description: Generate a Datadog metric query for production http 5xx rate by endpoint
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for summed `trace.http.request.hits`, restricted to production scopes with `status_code:5*`, grouped by `endpoint`, converted to a rate, with a five-minute maximum rollup.

# Solution

sum:trace.http.request.hits{env:prod,status_code:5*} by {endpoint}.as_rate().rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "endpoint": "/checkout"
    },
    "points": [
      [
        0,
        3.9
      ],
      [
        300,
        4.65
      ]
    ]
  },
  {
    "tags": {
      "endpoint": "/items"
    },
    "points": [
      [
        0,
        4.05
      ],
      [
        300,
        4.8
      ]
    ]
  },
  {
    "tags": {
      "endpoint": "/search"
    },
    "points": [
      [
        0,
        4.2
      ],
      [
        300,
        4.95
      ]
    ]
  }
]
```
