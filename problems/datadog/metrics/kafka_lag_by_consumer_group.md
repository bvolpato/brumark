---
name: Datadog Metrics - Kafka Lag by Consumer Group
description: Generate a Datadog metric query for peak Kafka ingestion lag by consumer group and datacenter
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a Datadog metric query for maximum `kafka.lag.partition.time_lag.ingestion` across all scopes, grouped by `consumer_group` and `datacenter`.

# Solution

max:kafka.lag.partition.time_lag.ingestion{*} by {consumer_group,datacenter}
# Expected Result

```json
[
  {
    "tags": {
      "consumer_group": "group-0",
      "datacenter": "us1.prod.example"
    },
    "points": [
      [
        0,
        59.0
      ],
      [
        60,
        66.0
      ],
      [
        120,
        73.0
      ],
      [
        180,
        80.0
      ],
      [
        240,
        87.0
      ],
      [
        300,
        94.0
      ],
      [
        360,
        101.0
      ],
      [
        420,
        108.0
      ],
      [
        480,
        115.0
      ],
      [
        540,
        122.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-1",
      "datacenter": "us3.prod.example"
    },
    "points": [
      [
        0,
        109.0
      ],
      [
        60,
        116.0
      ],
      [
        120,
        123.0
      ],
      [
        180,
        130.0
      ],
      [
        240,
        137.0
      ],
      [
        300,
        144.0
      ],
      [
        360,
        151.0
      ],
      [
        420,
        158.0
      ],
      [
        480,
        165.0
      ],
      [
        540,
        172.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-2",
      "datacenter": "eu1.prod.example"
    },
    "points": [
      [
        0,
        159.0
      ],
      [
        60,
        166.0
      ],
      [
        120,
        173.0
      ],
      [
        180,
        180.0
      ],
      [
        240,
        187.0
      ],
      [
        300,
        194.0
      ],
      [
        360,
        201.0
      ],
      [
        420,
        208.0
      ],
      [
        480,
        215.0
      ],
      [
        540,
        222.0
      ]
    ]
  },
  {
    "tags": {
      "consumer_group": "group-3",
      "datacenter": "us1.prod.example"
    },
    "points": [
      [
        0,
        209.0
      ],
      [
        60,
        216.0
      ],
      [
        120,
        223.0
      ],
      [
        180,
        230.0
      ],
      [
        240,
        237.0
      ],
      [
        300,
        244.0
      ],
      [
        360,
        251.0
      ],
      [
        420,
        258.0
      ],
      [
        480,
        265.0
      ],
      [
        540,
        272.0
      ]
    ]
  }
]
```
