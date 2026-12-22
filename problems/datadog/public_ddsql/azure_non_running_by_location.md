---
name: Public DDSQL - Non-Running Azure VMs by Location
description: Generate a public DDSQL query for non-running Azure VM inventory
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `azure.virtual_machine_instance` that counts non-running VMs by location. Return `location` and `COUNT(*) AS non_running_vms`. Require `LOWER(CAST(instance_view AS VARCHAR)) NOT LIKE '%powerstate/running%'`. Group by `location`, order by `non_running_vms DESC, location`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT location, COUNT(*) AS non_running_vms FROM azure.virtual_machine_instance WHERE LOWER(CAST(instance_view AS VARCHAR)) NOT LIKE '%powerstate/running%' GROUP BY location ORDER BY non_running_vms DESC, location OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "location": "eastus",
    "non_running_vms": 29
  },
  {
    "location": "westus2",
    "non_running_vms": 29
  },
  {
    "location": "westeurope",
    "non_running_vms": 26
  }
]
```
