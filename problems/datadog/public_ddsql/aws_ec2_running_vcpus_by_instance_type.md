---
name: Public DDSQL - Running EC2 vCPUs by Instance Type
description: Generate a public DDSQL capacity query for running EC2 instance types
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ec2_instance` that summarizes running capacity by instance type. Return `instance_type`, `COUNT(*) AS running_instances`, and `SUM(vcpu_count) AS running_vcpus`. Require running instances with `json_extract_path_text(state, 'name') = 'running'`. Group by `instance_type`, order by `running_vcpus DESC, instance_type`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT instance_type, COUNT(*) AS running_instances, SUM(vcpu_count) AS running_vcpus FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY instance_type ORDER BY running_vcpus DESC, instance_type OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "instance_type": "m7i.4xlarge",
    "running_instances": 45,
    "running_vcpus": 720
  },
  {
    "instance_type": "c7g.2xlarge",
    "running_instances": 45,
    "running_vcpus": 360
  },
  {
    "instance_type": "m7i.large",
    "running_instances": 46,
    "running_vcpus": 92
  },
  {
    "instance_type": "c7g.large",
    "running_instances": 44,
    "running_vcpus": 88
  }
]
```
