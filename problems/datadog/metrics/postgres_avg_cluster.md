---
name: Datadog Metrics - PostgreSQL Replication Delay by Cluster
description: Generate a Datadog metric query for postgresql replication delay by cluster
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for average `postgresql.replication_delay`, restricted to production scopes, grouped by `dbclusteridentifier`, with a five-minute average rollup.

# Solution

avg:postgresql.replication_delay{env:prod} by {dbclusteridentifier}.rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-0"
    },
    "points": [
      [
        0,
        9.5
      ],
      [
        300,
        19.5
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-1"
    },
    "points": [
      [
        0,
        20.5
      ],
      [
        300,
        30.5
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-2"
    },
    "points": [
      [
        0,
        31.5
      ],
      [
        300,
        41.5
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-3"
    },
    "points": [
      [
        0,
        42.5
      ],
      [
        300,
        52.5
      ]
    ]
  }
]
```
