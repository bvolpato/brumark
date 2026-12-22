---
name: Datadog Metrics - Production Kafka Partition Lag Rollup
description: Generate a Datadog Kafka lag query with partition-level production cohorts
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `kafka.lag.partition.time_lag.ingestion`, restricted to production scopes in datacenters beginning with `us`, grouped by `consumer_group`, `topic`, and `partition`, with a five-minute maximum rollup.

# Solution

max:kafka.lag.partition.time_lag.ingestion{env:prod,datacenter:us*} by {consumer_group,topic,partition}.rollup(max, 300)
# Expected Result

```json
[
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-0",
      "partition": "0"
    },
    "points": [
      [
        0,
        48.0
      ],
      [
        300,
        83.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-1",
      "partition": "0"
    },
    "points": [
      [
        0,
        60.0
      ],
      [
        300,
        95.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-2",
      "partition": "0"
    },
    "points": [
      [
        0,
        72.0
      ],
      [
        300,
        107.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-0",
      "partition": "1"
    },
    "points": [
      [
        0,
        53.0
      ],
      [
        300,
        88.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-1",
      "partition": "1"
    },
    "points": [
      [
        0,
        65.0
      ],
      [
        300,
        100.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-2",
      "partition": "1"
    },
    "points": [
      [
        0,
        77.0
      ],
      [
        300,
        112.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-0",
      "partition": "2"
    },
    "points": [
      [
        0,
        58.0
      ],
      [
        300,
        93.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-1",
      "partition": "2"
    },
    "points": [
      [
        0,
        70.0
      ],
      [
        300,
        105.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-2",
      "partition": "2"
    },
    "points": [
      [
        0,
        82.0
      ],
      [
        300,
        117.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-0",
      "topic": "topic-0",
      "partition": "3"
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
      "topic": "topic-1",
      "partition": "3"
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
      "topic": "topic-2",
      "partition": "3"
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
      "topic": "topic-0",
      "partition": "0"
    },
    "points": [
      [
        0,
        98.0
      ],
      [
        300,
        133.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-1",
      "partition": "0"
    },
    "points": [
      [
        0,
        110.0
      ],
      [
        300,
        145.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-2",
      "partition": "0"
    },
    "points": [
      [
        0,
        122.0
      ],
      [
        300,
        157.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-0",
      "partition": "1"
    },
    "points": [
      [
        0,
        103.0
      ],
      [
        300,
        138.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-1",
      "partition": "1"
    },
    "points": [
      [
        0,
        115.0
      ],
      [
        300,
        150.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-2",
      "partition": "1"
    },
    "points": [
      [
        0,
        127.0
      ],
      [
        300,
        162.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-0",
      "partition": "2"
    },
    "points": [
      [
        0,
        108.0
      ],
      [
        300,
        143.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-1",
      "partition": "2"
    },
    "points": [
      [
        0,
        120.0
      ],
      [
        300,
        155.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-2",
      "partition": "2"
    },
    "points": [
      [
        0,
        132.0
      ],
      [
        300,
        167.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "topic": "topic-0",
      "partition": "3"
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
      "topic": "topic-1",
      "partition": "3"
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
      "topic": "topic-2",
      "partition": "3"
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
      "consumer_group": "group-3",
      "topic": "topic-0",
      "partition": "0"
    },
    "points": [
      [
        0,
        198.0
      ],
      [
        300,
        233.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-1",
      "partition": "0"
    },
    "points": [
      [
        0,
        210.0
      ],
      [
        300,
        245.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-2",
      "partition": "0"
    },
    "points": [
      [
        0,
        222.0
      ],
      [
        300,
        257.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-0",
      "partition": "1"
    },
    "points": [
      [
        0,
        203.0
      ],
      [
        300,
        238.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-1",
      "partition": "1"
    },
    "points": [
      [
        0,
        215.0
      ],
      [
        300,
        250.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-2",
      "partition": "1"
    },
    "points": [
      [
        0,
        227.0
      ],
      [
        300,
        262.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-0",
      "partition": "2"
    },
    "points": [
      [
        0,
        208.0
      ],
      [
        300,
        243.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-1",
      "partition": "2"
    },
    "points": [
      [
        0,
        220.0
      ],
      [
        300,
        255.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-2",
      "partition": "2"
    },
    "points": [
      [
        0,
        232.0
      ],
      [
        300,
        267.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "topic": "topic-0",
      "partition": "3"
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
      "topic": "topic-1",
      "partition": "3"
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
      "topic": "topic-2",
      "partition": "3"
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
