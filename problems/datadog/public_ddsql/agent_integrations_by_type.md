---
name: Public DDSQL - Agent Integrations by Type
description: Generate a public DDSQL inventory query for Datadog Agent integration coverage
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `dd.datadog_agent_integrations` that ranks Agent integration coverage by check type.

Return `type AS integration_type` and `COUNT(*) AS hosts_reporting_integration`. Group by `type`, order by `hosts_reporting_integration DESC, integration_type`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT type AS integration_type, COUNT(*) AS hosts_reporting_integration FROM dd.datadog_agent_integrations GROUP BY type ORDER BY hosts_reporting_integration DESC, integration_type OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "integration_type": "postgres",
    "hosts_reporting_integration": 18
  },
  {
    "integration_type": "kubernetes",
    "hosts_reporting_integration": 17
  },
  {
    "integration_type": "prometheus",
    "hosts_reporting_integration": 17
  },
  {
    "integration_type": "envoy",
    "hosts_reporting_integration": 16
  },
  {
    "integration_type": "redis",
    "hosts_reporting_integration": 16
  }
]
```
