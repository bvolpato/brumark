---
name: Datadog Metrics - Production Kafka Lag by Group and Topic
description: Generate a Datadog metric query for production kafka lag by group and topic
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `kafka.lag.partition.time_lag.ingestion`, restricted to production scopes, grouped by `consumer_group` and `topic`, with a five-minute maximum rollup.

# Solution

max:kafka.lag.partition.time_lag.ingestion{env:prod} by {consumer_group,topic}.rollup(max, 300)

# Expected Result

```json
[
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-0"
    },
    "points": [
      [
        0,
        63.0
      ],
      [
        300,
        98.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-1"
    },
    "points": [
      [
        0,
        75.0
      ],
      [
        300,
        110.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-2"
    },
    "points": [
      [
        0,
        87.0
      ],
      [
        300,
        122.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-0"
    },
    "points": [
      [
        0,
        113.0
      ],
      [
        300,
        148.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-1"
    },
    "points": [
      [
        0,
        125.0
      ],
      [
        300,
        160.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-2"
    },
    "points": [
      [
        0,
        137.0
      ],
      [
        300,
        172.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "topic": "topic-0"
    },
    "points": [
      [
        0,
        163.0
      ],
      [
        300,
        198.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "topic": "topic-1"
    },
    "points": [
      [
        0,
        175.0
      ],
      [
        300,
        210.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "topic": "topic-2"
    },
    "points": [
      [
        0,
        187.0
      ],
      [
        300,
        222.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-0"
    },
    "points": [
      [
        0,
        213.0
      ],
      [
        300,
        248.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-1"
    },
    "points": [
      [
        0,
        225.0
      ],
      [
        300,
        260.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-2"
    },
    "points": [
      [
        0,
        237.0
      ],
      [
        300,
        272.0
      ]
    ]
  }
]
```
