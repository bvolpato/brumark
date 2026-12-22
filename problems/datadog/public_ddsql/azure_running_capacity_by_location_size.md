---
name: Public DDSQL - Running Azure VM Capacity by Location and Size
description: Generate a public DDSQL query for running Azure VM cohorts by location and size
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `azure.virtual_machine_instance` that counts running VMs by location and size.

Return `location`, `vm_size`, and `COUNT(*) AS running_vms`. Require `CAST(instance_view AS VARCHAR) LIKE '%powerstate/running%'`. Group by `location, vm_size`, retain groups with at least `3` VMs, order by `running_vms DESC, location, vm_size`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT location, vm_size, COUNT(*) AS running_vms FROM azure.virtual_machine_instance WHERE CAST(instance_view AS VARCHAR) LIKE '%powerstate/running%' GROUP BY location, vm_size HAVING COUNT(*) >= 3 ORDER BY running_vms DESC, location, vm_size OFFSET 0 LIMIT 30
# Expected Result

```json
[]
```
