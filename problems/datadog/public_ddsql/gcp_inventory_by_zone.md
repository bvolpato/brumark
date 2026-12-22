---
name: Public DDSQL - GCP Instance Inventory by Zone
description: Generate a public DDSQL zone-distribution query for GCP
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `gcp.compute_instance` that counts all instances by zone. Return `zone` and `COUNT(*) AS instance_count`. Group by `zone`, order by `instance_count DESC, zone`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT zone, COUNT(*) AS instance_count FROM gcp.compute_instance GROUP BY zone ORDER BY instance_count DESC, zone OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "zone": "us-central1-a",
    "instance_count": 47
  },
  {
    "zone": "us-central1-b",
    "instance_count": 47
  },
  {
    "zone": "europe-west1-b",
    "instance_count": 46
  }
]
```
