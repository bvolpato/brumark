---
name: Public DDSQL - Azure Virtual Machines by Power State
description: Generate a public DDSQL inventory query for Azure VM power-state cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `azure.virtual_machine_instance` that counts VMs by location and effective power state.

Return `location`, a `CASE` expression aliased as `power_state`, and `COUNT(*) AS vm_count`. Map `instance_view` text containing `powerstate/running`, `powerstate/stopped`, or `powerstate/deallocated` to `running`, `stopped`, or `deallocated`; map remaining values to `other`. Group by `location` and same `CASE` expression. Order by `3 DESC, 1, 2`, then paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT location, CASE WHEN LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/running%' THEN 'running' WHEN LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/stopped%' THEN 'stopped' WHEN LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/deallocated%' THEN 'deallocated' ELSE 'other' END AS power_state, COUNT(*) AS vm_count FROM azure.virtual_machine_instance GROUP BY location, CASE WHEN LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/running%' THEN 'running' WHEN LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/stopped%' THEN 'stopped' WHEN LOWER(CAST(instance_view AS VARCHAR)) LIKE '%powerstate/deallocated%' THEN 'deallocated' ELSE 'other' END ORDER BY 3 DESC, 1, 2 OFFSET 0 LIMIT 30
# Expected Result

```json
[
  {
    "location": "westeurope",
    "power_state": "running",
    "vm_count": 20
  },
  {
    "location": "eastus",
    "power_state": "running",
    "vm_count": 18
  },
  {
    "location": "westus2",
    "power_state": "running",
    "vm_count": 18
  },
  {
    "location": "eastus",
    "power_state": "other",
    "vm_count": 10
  },
  {
    "location": "eastus",
    "power_state": "stopped",
    "vm_count": 10
  },
  {
    "location": "westeurope",
    "power_state": "deallocated",
    "vm_count": 10
  },
  {
    "location": "westus2",
    "power_state": "other",
    "vm_count": 10
  },
  {
    "location": "westus2",
    "power_state": "stopped",
    "vm_count": 10
  },
  {
    "location": "eastus",
    "power_state": "deallocated",
    "vm_count": 9
  },
  {
    "location": "westus2",
    "power_state": "deallocated",
    "vm_count": 9
  },
  {
    "location": "westeurope",
    "power_state": "other",
    "vm_count": 8
  },
  {
    "location": "westeurope",
    "power_state": "stopped",
    "vm_count": 8
  }
]
```
