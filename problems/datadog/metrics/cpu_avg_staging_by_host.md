---
name: Datadog Metrics - Staging CPU by Host
description: Generate a Datadog metric query for staging cpu by host
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a Datadog metric query for average `system.cpu.user`, restricted to staging scopes, grouped by `host`, with a five-minute average rollup.

# Solution

avg:system.cpu.user{env:staging} by {host}.rollup(avg, 300)

# Expected Result

```json
[
  {
    "tags": {
      "host": "catalog-service-host-0"
    },
    "points": [
      [
        0,
        24.5
      ],
      [
        300,
        29.5
      ]
    ]
  },
  {
    "tags": {
      "host": "catalog-service-host-1"
    },
    "points": [
      [
        0,
        27.5
      ],
      [
        300,
        32.5
      ]
    ]
  },
  {
    "tags": {
      "host": "catalog-service-host-2"
    },
    "points": [
      [
        0,
        30.5
      ],
      [
        300,
        35.5
      ]
    ]
  },
  {
    "tags": {
      "host": "email-worker-host-0"
    },
    "points": [
      [
        0,
        14.5
      ],
      [
        300,
        19.5
      ]
    ]
  },
  {
    "tags": {
      "host": "email-worker-host-1"
    },
    "points": [
      [
        0,
        17.5
      ],
      [
        300,
        22.5
      ]
    ]
  },
  {
    "tags": {
      "host": "email-worker-host-2"
    },
    "points": [
      [
        0,
        20.5
      ],
      [
        300,
        25.5
      ]
    ]
  },
  {
    "tags": {
      "host": "ledger-service-host-0"
    },
    "points": [
      [
        0,
        34.5
      ],
      [
        300,
        39.5
      ]
    ]
  },
  {
    "tags": {
      "host": "ledger-service-host-1"
    },
    "points": [
      [
        0,
        37.5
      ],
      [
        300,
        42.5
      ]
    ]
  },
  {
    "tags": {
      "host": "ledger-service-host-2"
    },
    "points": [
      [
        0,
        40.5
      ],
      [
        300,
        45.5
      ]
    ]
  }
]
```
