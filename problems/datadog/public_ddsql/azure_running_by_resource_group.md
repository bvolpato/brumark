---
name: Public DDSQL - Running Azure VMs by Resource Group
description: Generate a public DDSQL query for running Azure VM cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `azure.virtual_machine_instance` that counts running VMs by resource group. Return `resource_group` and `COUNT(*) AS running_vms`. Require `LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/running%'`. Group by `resource_group`, order by `running_vms DESC, resource_group`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT resource_group, COUNT(*) AS running_vms FROM azure.virtual_machine_instance WHERE LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/running%' GROUP BY resource_group ORDER BY running_vms DESC, resource_group OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "resource_group": "rg-0",
    "running_vms": 12
  },
  {
    "resource_group": "rg-1",
    "running_vms": 12
  },
  {
    "resource_group": "rg-2",
    "running_vms": 12
  },
  {
    "resource_group": "rg-3",
    "running_vms": 10
  },
  {
    "resource_group": "rg-4",
    "running_vms": 10
  }
]
```
