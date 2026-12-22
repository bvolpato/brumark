---
name: Public DDSQL - Error Logs by Message
description: Generate a public DDSQL logs query for error-message clustering
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query using `dd.logs(...)` that clusters errors by message over last hour. Call `dd.logs` with `columns => ARRAY['timestamp','status','message']`, `filter => 'status:error'`, `from_timestamp => NOW() - INTERVAL '1 hour'`, and `to_timestamp => NOW()`. Alias returned columns as `(timestamp TIMESTAMP, status VARCHAR, message VARCHAR)`. Return `message` and `COUNT(*) AS error_logs`. Group by message, order by `error_logs DESC, message`, and paginate with `OFFSET 0 LIMIT 20`.

# Solution

SELECT message, COUNT(*) AS error_logs FROM dd.logs(columns => ARRAY['timestamp','status','message'], filter => 'status:error', from_timestamp => NOW() - INTERVAL '1 hour', to_timestamp => NOW()) AS (timestamp TIMESTAMP, status VARCHAR, message VARCHAR) GROUP BY message ORDER BY error_logs DESC, message OFFSET 0 LIMIT 20

# Expected Result

```json
[
  {
    "message": "database connection pool exhausted",
    "error_logs": 112
  },
  {
    "message": "received 503 from upstream",
    "error_logs": 112
  },
  {
    "message": "request timed out",
    "error_logs": 112
  }
]
```
