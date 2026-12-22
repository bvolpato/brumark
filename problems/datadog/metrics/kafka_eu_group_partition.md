---
name: Datadog Metrics - EU Kafka Lag by Group and Partition
description: Generate a Datadog metric query for eu kafka lag by group and partition
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for average `kafka.lag.partition.time_lag.ingestion`, restricted to EU production scopes, grouped by `consumer_group` and `partition`, with a five-minute average rollup.

# Solution

avg:kafka.lag.partition.time_lag.ingestion{env:prod,datacenter:eu*} by {consumer_group,partition}.rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "consumer_group": "group-2",
      "partition": "0"
    },
    "points": [
      [
        0,
        146.0
      ],
      [
        300,
        181.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "partition": "1"
    },
    "points": [
      [
        0,
        151.0
      ],
      [
        300,
        186.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "partition": "2"
    },
    "points": [
      [
        0,
        156.0
      ],
      [
        300,
        191.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "partition": "3"
    },
    "points": [
      [
        0,
        161.0
      ],
      [
        300,
        196.0
      ]
    ]
  }
]
```
