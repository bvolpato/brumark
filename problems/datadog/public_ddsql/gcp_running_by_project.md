---
name: Public DDSQL - Running GCP Instances by Project
description: Generate a public DDSQL project-capacity query for GCP
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `gcp.compute_instance` that counts running instances by project. Return `project_id` and `COUNT(*) AS running_instances`. Require `gcp_status = 'RUNNING'`. Group by `project_id`, order by `running_instances DESC, project_id`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT project_id, COUNT(*) AS running_instances FROM gcp.compute_instance WHERE gcp_status = 'RUNNING' GROUP BY project_id ORDER BY running_instances DESC, project_id OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "project_id": "project-1",
    "running_instances": 28
  },
  {
    "project_id": "project-2",
    "running_instances": 28
  },
  {
    "project_id": "project-3",
    "running_instances": 28
  },
  {
    "project_id": "project-0",
    "running_instances": 21
  }
]
```
