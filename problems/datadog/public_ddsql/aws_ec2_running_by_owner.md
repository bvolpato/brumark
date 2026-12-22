---
name: Public DDSQL - Running EC2 Instances by Owner
description: Generate a public DDSQL ownership query for running EC2 instances
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ec2_instance` that counts running instances by owner. Define `owner` as `COALESCE(tags->'service', tags->'team', 'unknown')`. Return `owner`, `COUNT(*) AS running_instances`, and `SUM(vcpu_count) AS running_vcpus`. Require running instances with `json_extract_path_text(state, 'name') = 'running'`. Group by same owner expression, retain groups with at least `3` instances, order by `running_instances DESC, owner`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT COALESCE(tags->'service', tags->'team', 'unknown') AS owner, COUNT(*) AS running_instances, SUM(vcpu_count) AS running_vcpus FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY COALESCE(tags->'service', tags->'team', 'unknown') HAVING COUNT(*) >= 3 ORDER BY running_instances DESC, owner OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "owner": "unknown",
    "running_instances": 16,
    "running_vcpus": 112
  },
  {
    "owner": "team-2",
    "running_instances": 8,
    "running_vcpus": 96
  },
  {
    "owner": "team-3",
    "running_instances": 8,
    "running_vcpus": 16
  },
  {
    "owner": "team-4",
    "running_instances": 8,
    "running_vcpus": 96
  },
  {
    "owner": "auth-service",
    "running_instances": 7,
    "running_vcpus": 40
  },
  {
    "owner": "email-worker",
    "running_instances": 6,
    "running_vcpus": 46
  },
  {
    "owner": "feed-service",
    "running_instances": 6,
    "running_vcpus": 40
  },
  {
    "owner": "order-service",
    "running_instances": 6,
    "running_vcpus": 46
  },
  {
    "owner": "shipping-service",
    "running_instances": 6,
    "running_vcpus": 52
  },
  {
    "owner": "web-storefront",
    "running_instances": 6,
    "running_vcpus": 52
  },
  {
    "owner": "api-gateway",
    "running_instances": 5,
    "running_vcpus": 38
  },
  {
    "owner": "billing-worker",
    "running_instances": 5,
    "running_vcpus": 30
  },
  {
    "owner": "cart-service",
    "running_instances": 5,
    "running_vcpus": 44
  },
  {
    "owner": "catalog-service",
    "running_instances": 5,
    "running_vcpus": 22
  },
  {
    "owner": "checkout-service",
    "running_instances": 5,
    "running_vcpus": 22
  },
  {
    "owner": "checkout-ui",
    "running_instances": 5,
    "running_vcpus": 36
  },
  {
    "owner": "ledger-service",
    "running_instances": 5,
    "running_vcpus": 30
  },
  {
    "owner": "payment-service",
    "running_instances": 5,
    "running_vcpus": 30
  },
  {
    "owner": "pricing-service",
    "running_instances": 5,
    "running_vcpus": 22
  },
  {
    "owner": "profile-service",
    "running_instances": 5,
    "running_vcpus": 30
  },
  {
    "owner": "recommendation-service",
    "running_instances": 5,
    "running_vcpus": 38
  },
  {
    "owner": "report-generator",
    "running_instances": 5,
    "running_vcpus": 30
  },
  {
    "owner": "review-service",
    "running_instances": 5,
    "running_vcpus": 36
  },
  {
    "owner": "wishlist-service",
    "running_instances": 5,
    "running_vcpus": 36
  },
  {
    "owner": "worker-indexer",
    "running_instances": 5,
    "running_vcpus": 44
  },
  {
    "owner": "edge-proxy",
    "running_instances": 4,
    "running_vcpus": 28
  },
  {
    "owner": "fraud-scorer",
    "running_instances": 4,
    "running_vcpus": 28
  },
  {
    "owner": "fulfillment-worker",
    "running_instances": 4,
    "running_vcpus": 28
  },
  {
    "owner": "inventory-service",
    "running_instances": 4,
    "running_vcpus": 22
  },
  {
    "owner": "notification-service",
    "running_instances": 4,
    "running_vcpus": 14
  },
  {
    "owner": "search-service",
    "running_instances": 4,
    "running_vcpus": 28
  },
  {
    "owner": "session-service",
    "running_instances": 4,
    "running_vcpus": 28
  }
]
```
