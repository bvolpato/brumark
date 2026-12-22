---
name: Public DDSQL - Azure VM Inventory by Location and Resource Group
description: Generate a public DDSQL resource-group inventory query for Azure VMs
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `azure.virtual_machine_instance` that counts VMs by location and resource group. Return `location`, `resource_group`, and `COUNT(*) AS vm_count`. Group by `location, resource_group`, order by `vm_count DESC, location, resource_group`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT location, resource_group, COUNT(*) AS vm_count FROM azure.virtual_machine_instance GROUP BY location, resource_group ORDER BY vm_count DESC, location, resource_group OFFSET 0 LIMIT 30

# Expected Result

```json
[
  {
    "location": "eastus",
    "resource_group": "rg-0",
    "vm_count": 10
  },
  {
    "location": "eastus",
    "resource_group": "rg-1",
    "vm_count": 10
  },
  {
    "location": "eastus",
    "resource_group": "rg-2",
    "vm_count": 10
  },
  {
    "location": "westeurope",
    "resource_group": "rg-0",
    "vm_count": 10
  },
  {
    "location": "westeurope",
    "resource_group": "rg-1",
    "vm_count": 10
  },
  {
    "location": "westeurope",
    "resource_group": "rg-2",
    "vm_count": 10
  },
  {
    "location": "westus2",
    "resource_group": "rg-0",
    "vm_count": 10
  },
  {
    "location": "westus2",
    "resource_group": "rg-1",
    "vm_count": 10
  },
  {
    "location": "westus2",
    "resource_group": "rg-2",
    "vm_count": 10
  },
  {
    "location": "eastus",
    "resource_group": "rg-3",
    "vm_count": 9
  },
  {
    "location": "westus2",
    "resource_group": "rg-4",
    "vm_count": 9
  },
  {
    "location": "eastus",
    "resource_group": "rg-4",
    "vm_count": 8
  },
  {
    "location": "westeurope",
    "resource_group": "rg-3",
    "vm_count": 8
  },
  {
    "location": "westeurope",
    "resource_group": "rg-4",
    "vm_count": 8
  },
  {
    "location": "westus2",
    "resource_group": "rg-3",
    "vm_count": 8
  }
]
```
