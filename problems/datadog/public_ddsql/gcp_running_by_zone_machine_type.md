---
name: Public DDSQL - Running GCP Instances by Zone and Machine Type
description: Generate a public DDSQL query for running GCP capacity cohorts by zone
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `gcp.compute_instance` that counts running GCP instances by zone and machine type.

Extract `machine_type_name` with `SPLIT_PART(machine_type, '/', 11)`. Return `zone`, `machine_type_name`, and `COUNT(*) AS running_instances`. Require `gcp_status = 'RUNNING'`. Group by `zone` and same `SPLIT_PART` expression, retain groups with at least `3` instances, order by `running_instances DESC, zone, machine_type_name`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT zone, SPLIT_PART(machine_type, '/', 11) AS machine_type_name, COUNT(*) AS running_instances FROM gcp.compute_instance WHERE gcp_status = 'RUNNING' GROUP BY zone, SPLIT_PART(machine_type, '/', 11) HAVING COUNT(*) >= 3 ORDER BY running_instances DESC, zone, machine_type_name OFFSET 0 LIMIT 30
# Expected Result

```json
[
  {
    "zone": "europe-west1-b",
    "machine_type_name": "e2-medium",
    "running_instances": 12
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "e2-medium",
    "running_instances": 12
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "e2-medium",
    "running_instances": 11
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "n2-standard-4",
    "running_instances": 10
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "n2-standard-4",
    "running_instances": 10
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "c3-standard-8",
    "running_instances": 8
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "n2-standard-8",
    "running_instances": 8
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "n2-standard-4",
    "running_instances": 8
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "c3-standard-8",
    "running_instances": 7
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "n2-standard-8",
    "running_instances": 7
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "n2-standard-8",
    "running_instances": 6
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "c3-standard-8",
    "running_instances": 6
  }
]
```
