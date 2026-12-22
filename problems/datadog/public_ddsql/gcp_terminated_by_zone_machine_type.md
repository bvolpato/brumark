---
name: Public DDSQL - Terminated GCP Instances by Zone and Type
description: Generate a public DDSQL query for terminated GCP cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `gcp.compute_instance` that counts terminated instances by zone and machine type. Extract `machine_type_name` with `SPLIT_PART(machine_type, '/', 11)`. Return `zone`, `machine_type_name`, and `COUNT(*) AS terminated_instances`. Require `gcp_status = 'TERMINATED'`. Group by zone and same type expression, order by `terminated_instances DESC, zone, machine_type_name`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT zone, SPLIT_PART(machine_type, '/', 11) AS machine_type_name, COUNT(*) AS terminated_instances FROM gcp.compute_instance WHERE gcp_status = 'TERMINATED' GROUP BY zone, SPLIT_PART(machine_type, '/', 11) ORDER BY terminated_instances DESC, zone, machine_type_name OFFSET 0 LIMIT 30

# Expected Result

```json
[
  {
    "zone": "us-central1-a",
    "machine_type_name": "n2-standard-4",
    "terminated_instances": 5
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "n2-standard-4",
    "terminated_instances": 5
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "n2-standard-4",
    "terminated_instances": 4
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "c3-standard-8",
    "terminated_instances": 3
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "e2-medium",
    "terminated_instances": 3
  },
  {
    "zone": "us-central1-b",
    "machine_type_name": "n2-standard-8",
    "terminated_instances": 3
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "c3-standard-8",
    "terminated_instances": 2
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "e2-medium",
    "terminated_instances": 2
  },
  {
    "zone": "europe-west1-b",
    "machine_type_name": "n2-standard-8",
    "terminated_instances": 2
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "c3-standard-8",
    "terminated_instances": 2
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "e2-medium",
    "terminated_instances": 2
  },
  {
    "zone": "us-central1-a",
    "machine_type_name": "n2-standard-8",
    "terminated_instances": 2
  }
]
```
