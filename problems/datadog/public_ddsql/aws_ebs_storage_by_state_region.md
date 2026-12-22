---
name: Public DDSQL - EBS Storage by State and Region
description: Generate a public DDSQL storage-distribution query for EBS inventory
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ebs_volume` that summarizes storage by state and region. Return `state`, `region`, `COUNT(*) AS volume_count`, and `SUM(size) AS total_size_gb`. Group by `state, region`, order by `total_size_gb DESC, state, region`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT state, region, COUNT(*) AS volume_count, SUM(size) AS total_size_gb FROM aws.ebs_volume GROUP BY state, region ORDER BY total_size_gb DESC, state, region OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "state": "in-use",
    "region": "eu-west-1",
    "volume_count": 43,
    "total_size_gb": 10800
  },
  {
    "state": "in-use",
    "region": "us-east-1",
    "volume_count": 43,
    "total_size_gb": 10700
  },
  {
    "state": "in-use",
    "region": "us-west-2",
    "volume_count": 40,
    "total_size_gb": 10000
  },
  {
    "state": "available",
    "region": "us-east-1",
    "volume_count": 13,
    "total_size_gb": 3650
  },
  {
    "state": "available",
    "region": "us-west-2",
    "volume_count": 16,
    "total_size_gb": 2800
  },
  {
    "state": "available",
    "region": "eu-west-1",
    "volume_count": 13,
    "total_size_gb": 2450
  }
]
```
