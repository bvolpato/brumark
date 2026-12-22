---
name: Public DDSQL - Enabled Agent Integrations by Type
description: Generate a public DDSQL query for enabled Agent check coverage
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `dd.datadog_agent_integrations` that counts enabled checks by type. Return `type AS integration_type` and `COUNT(*) AS enabled_checks`. Require `enabled = TRUE`. Group by `type`, order by `enabled_checks DESC, integration_type`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT type AS integration_type, COUNT(*) AS enabled_checks FROM dd.datadog_agent_integrations WHERE enabled = TRUE GROUP BY type ORDER BY enabled_checks DESC, integration_type OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "integration_type": "postgres",
    "enabled_checks": 18
  },
  {
    "integration_type": "kubernetes",
    "enabled_checks": 17
  },
  {
    "integration_type": "prometheus",
    "enabled_checks": 17
  },
  {
    "integration_type": "envoy",
    "enabled_checks": 16
  },
  {
    "integration_type": "redis",
    "enabled_checks": 16
  }
]
```
