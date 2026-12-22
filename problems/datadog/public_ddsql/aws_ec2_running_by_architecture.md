---
name: Public DDSQL - Running EC2 Instances by Architecture
description: Generate a public DDSQL inventory query for running EC2 capacity by CPU architecture
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ec2_instance` that counts running EC2 instances by CPU architecture.

Return `architecture`, then `COUNT(*) AS running_instances`. Treat an instance as running when `json_extract_path_text(state, 'name') = 'running'`. Group by `architecture`, order by `running_instances DESC`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT architecture, COUNT(*) AS running_instances FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY architecture ORDER BY running_instances DESC OFFSET 0 LIMIT 20
# Expected Result

```json
[
  {
    "architecture": "x86_64",
    "running_instances": 91
  },
  {
    "architecture": "arm64",
    "running_instances": 89
  }
]
```
