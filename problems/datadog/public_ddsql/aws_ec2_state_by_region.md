---
name: Public DDSQL - EC2 State Inventory by Region
description: Generate a public DDSQL state distribution query for EC2 inventory
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ec2_instance` that counts inventory by region and state. Return `region`, `json_extract_path_text(state, 'name') AS state_name`, and `COUNT(*) AS instance_count`. Group by region and same state expression, order by `instance_count DESC, region, state_name`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT region, json_extract_path_text(state, 'name') AS state_name, COUNT(*) AS instance_count FROM aws.ec2_instance GROUP BY region, json_extract_path_text(state, 'name') ORDER BY instance_count DESC, region, state_name OFFSET 0 LIMIT 30

# Expected Result

```json
[
  {
    "region": "us-east-1",
    "state_name": "running",
    "instance_count": 61
  },
  {
    "region": "eu-west-1",
    "state_name": "running",
    "instance_count": 60
  },
  {
    "region": "us-west-2",
    "state_name": "running",
    "instance_count": 59
  },
  {
    "region": "us-west-2",
    "state_name": "stopped",
    "instance_count": 16
  },
  {
    "region": "eu-west-1",
    "state_name": "stopped",
    "instance_count": 14
  },
  {
    "region": "us-east-1",
    "state_name": "stopped",
    "instance_count": 14
  }
]
```
