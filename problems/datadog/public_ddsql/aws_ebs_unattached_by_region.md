---
name: Public DDSQL - Unattached EBS Footprint by Region
description: Generate a public DDSQL query for unattached EBS capacity and provisioned IOPS
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ebs_volume` that summarizes unattached EBS footprint by region.

Treat `state = 'available'` as unattached. Return `region`, `COUNT(*) AS unattached_volumes`, `SUM(size) AS unattached_size_gb`, and `SUM(COALESCE(iops, 0)) AS provisioned_iops`. Group by `region`, retain groups with at least `500` unattached GB, order by `unattached_size_gb DESC, region`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT region, COUNT(*) AS unattached_volumes, SUM(size) AS unattached_size_gb, SUM(COALESCE(iops, 0)) AS provisioned_iops FROM aws.ebs_volume WHERE state = 'available' GROUP BY region HAVING SUM(size) >= 500 ORDER BY unattached_size_gb DESC, region OFFSET 0 LIMIT 20
# Expected Result

```json
[
  {
    "region": "us-east-1",
    "unattached_volumes": 13,
    "unattached_size_gb": 3650,
    "provisioned_iops": 19000
  },
  {
    "region": "us-west-2",
    "unattached_volumes": 16,
    "unattached_size_gb": 2800,
    "provisioned_iops": 25000
  },
  {
    "region": "eu-west-1",
    "unattached_volumes": 13,
    "unattached_size_gb": 2450,
    "provisioned_iops": 22500
  }
]
```
