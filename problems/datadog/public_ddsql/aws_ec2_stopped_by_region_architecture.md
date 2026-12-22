---
name: Public DDSQL - Stopped EC2 Instances by Region and Architecture
description: Generate a public DDSQL inventory query for stopped EC2 cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ec2_instance` that counts stopped instances by region and architecture. Return `region`, `architecture`, and `COUNT(*) AS stopped_instances`. Require `json_extract_path_text(state, 'name') = 'stopped'`. Group by `region, architecture`, order by `stopped_instances DESC, region, architecture`, and paginate with `OFFSET 0 LIMIT 30`.

# Solution

SELECT region, architecture, COUNT(*) AS stopped_instances FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'stopped' GROUP BY region, architecture ORDER BY stopped_instances DESC, region, architecture OFFSET 0 LIMIT 30

# Expected Result

```json
[
  {
    "region": "us-east-1",
    "architecture": "arm64",
    "stopped_instances": 8
  },
  {
    "region": "us-west-2",
    "architecture": "arm64",
    "stopped_instances": 8
  },
  {
    "region": "us-west-2",
    "architecture": "x86_64",
    "stopped_instances": 8
  },
  {
    "region": "eu-west-1",
    "architecture": "arm64",
    "stopped_instances": 7
  },
  {
    "region": "eu-west-1",
    "architecture": "x86_64",
    "stopped_instances": 7
  },
  {
    "region": "us-east-1",
    "architecture": "x86_64",
    "stopped_instances": 6
  }
]
```
