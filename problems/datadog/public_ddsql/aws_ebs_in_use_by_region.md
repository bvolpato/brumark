---
name: Public DDSQL - Attached EBS Storage by Region
description: Generate a public DDSQL regional query for attached EBS storage
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ebs_volume` for attached volumes. Return `region`, `COUNT(*) AS attached_volumes`, and `SUM(size) AS attached_size_gb`. Require `state = 'in-use'`. Group by `region`, order by `attached_size_gb DESC, region`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT region, COUNT(*) AS attached_volumes, SUM(size) AS attached_size_gb FROM aws.ebs_volume WHERE state = 'in-use' GROUP BY region ORDER BY attached_size_gb DESC, region OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "region": "eu-west-1",
    "attached_volumes": 43,
    "attached_size_gb": 10800
  },
  {
    "region": "us-east-1",
    "attached_volumes": 43,
    "attached_size_gb": 10700
  },
  {
    "region": "us-west-2",
    "attached_volumes": 40,
    "attached_size_gb": 10000
  }
]
```
