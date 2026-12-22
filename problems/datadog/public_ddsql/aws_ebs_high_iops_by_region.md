---
name: Public DDSQL - High IOPS EBS Volumes by Region
description: Generate a public DDSQL query for provisioned EBS IOPS cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ebs_volume` that finds high-IOPS volumes. Return `region`, `COUNT(*) AS high_iops_volumes`, and `SUM(iops) AS provisioned_iops`. Require `COALESCE(iops, 0) >= 2500`. Group by `region`, order by `provisioned_iops DESC, region`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT region, COUNT(*) AS high_iops_volumes, SUM(iops) AS provisioned_iops FROM aws.ebs_volume WHERE COALESCE(iops, 0) >= 2500 GROUP BY region ORDER BY provisioned_iops DESC, region OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "region": "eu-west-1",
    "high_iops_volumes": 19,
    "provisioned_iops": 57500
  },
  {
    "region": "us-east-1",
    "high_iops_volumes": 19,
    "provisioned_iops": 56500
  },
  {
    "region": "us-west-2",
    "high_iops_volumes": 18,
    "provisioned_iops": 54000
  }
]
```
