---
name: Datadog Metrics - Redis Memory by Cache and Host
description: Generate a Datadog Redis memory query with cache-host cohorts
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `redis.mem.used`, restricted to production scopes, grouped by `cache` and `redis_host`, with a five-minute maximum rollup.

# Solution

max:redis.mem.used{env:prod} by {cache,redis_host}.rollup(max, 300)
# Expected Result

```json
[
  {
    "tags": {
      "cache": "redis-cache-0",
      "redis_host": "redis-0-host-0"
    },
    "points": [
      [
        0,
        104000000.0
      ],
      [
        300,
        109000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-0",
      "redis_host": "redis-0-host-1"
    },
    "points": [
      [
        0,
        109000000.0
      ],
      [
        300,
        114000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-1",
      "redis_host": "redis-1-host-0"
    },
    "points": [
      [
        0,
        124000000.0
      ],
      [
        300,
        129000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-1",
      "redis_host": "redis-1-host-1"
    },
    "points": [
      [
        0,
        129000000.0
      ],
      [
        300,
        134000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-2",
      "redis_host": "redis-2-host-0"
    },
    "points": [
      [
        0,
        144000000.0
      ],
      [
        300,
        149000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-2",
      "redis_host": "redis-2-host-1"
    },
    "points": [
      [
        0,
        149000000.0
      ],
      [
        300,
        154000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-3",
      "redis_host": "redis-3-host-0"
    },
    "points": [
      [
        0,
        164000000.0
      ],
      [
        300,
        169000000.0
      ]
    ]
  },
  {
    "tags": {
      "cache": "redis-cache-3",
      "redis_host": "redis-3-host-1"
    },
    "points": [
      [
        0,
        169000000.0
      ],
      [
        300,
        174000000.0
      ]
    ]
  }
]
```
