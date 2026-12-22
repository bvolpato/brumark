---
name: Datadog Metrics - PostgreSQL Replication Delay by Cluster and Host
description: Generate a Datadog PostgreSQL replication-delay query with host-level rollup
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `postgresql.replication_delay`, restricted to production scopes with service names beginning with `postgres-`, grouped by `dbclusteridentifier` and `host`, with a five-minute maximum rollup.

# Solution

max:postgresql.replication_delay{env:prod,service:postgres-*} by {dbclusteridentifier,host}.rollup(max, 300)
# Expected Result

```json
[
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-0",
      "host": "postgres-0-host-0"
    },
    "points": [
      [
        0,
        11.0
      ],
      [
        300,
        21.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-0",
      "host": "postgres-0-host-1"
    },
    "points": [
      [
        0,
        16.0
      ],
      [
        300,
        26.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-1",
      "host": "postgres-1-host-0"
    },
    "points": [
      [
        0,
        22.0
      ],
      [
        300,
        32.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-1",
      "host": "postgres-1-host-1"
    },
    "points": [
      [
        0,
        27.0
      ],
      [
        300,
        37.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-2",
      "host": "postgres-2-host-0"
    },
    "points": [
      [
        0,
        33.0
      ],
      [
        300,
        43.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-2",
      "host": "postgres-2-host-1"
    },
    "points": [
      [
        0,
        38.0
      ],
      [
        300,
        48.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-3",
      "host": "postgres-3-host-0"
    },
    "points": [
      [
        0,
        44.0
      ],
      [
        300,
        54.0
      ]
    ]
  },
  {
    "tags": {
      "dbclusteridentifier": "postgres-cluster-3",
      "host": "postgres-3-host-1"
    },
    "points": [
      [
        0,
        49.0
      ],
      [
        300,
        59.0
      ]
    ]
  }
]
```
