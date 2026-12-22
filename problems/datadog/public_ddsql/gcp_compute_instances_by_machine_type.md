---
name: Public DDSQL - GCP Compute Instances by Machine Type
description: Generate a public DDSQL inventory query that counts GCP compute instances by machine type
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `gcp.compute_instance` that counts GCP compute instances by machine type.

Extract `machine_type_name` with `SPLIT_PART(machine_type, '/', 11)`. Return `machine_type_name`, then `COUNT(*) AS instance_count`. Group by same `SPLIT_PART` expression, order by `instance_count DESC, machine_type_name`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT SPLIT_PART(machine_type, '/', 11) AS machine_type_name, COUNT(*) AS instance_count FROM gcp.compute_instance GROUP BY SPLIT_PART(machine_type, '/', 11) ORDER BY instance_count DESC, machine_type_name OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "machine_type_name": "e2-medium",
    "instance_count": 42
  },
  {
    "machine_type_name": "n2-standard-4",
    "instance_count": 42
  },
  {
    "machine_type_name": "c3-standard-8",
    "instance_count": 28
  },
  {
    "machine_type_name": "n2-standard-8",
    "instance_count": 28
  }
]
```
