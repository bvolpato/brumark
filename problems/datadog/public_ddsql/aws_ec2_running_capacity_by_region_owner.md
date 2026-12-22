---
name: Public DDSQL - Running EC2 Capacity by Region and Owner
description: Generate a public DDSQL inventory query for substantial running EC2 capacity cohorts
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ec2_instance` that identifies substantial running EC2 capacity cohorts by region and owner.

Define `owner` as `COALESCE(tags->'service', tags->'team', 'unknown')`. Return `region`, `owner`, `SUM(vcpu_count) AS running_vcpus`, and `COUNT(*) AS running_instances`. Require running instances with `json_extract_path_text(state, 'name') = 'running'`. Group by `region` and same owner expression, retain groups with at least `16` running vCPUs, order by `running_vcpus DESC, region, owner`, and paginate with `OFFSET 0 LIMIT 40`.

# Solution

SELECT region, COALESCE(tags->'service', tags->'team', 'unknown') AS owner, SUM(vcpu_count) AS running_vcpus, COUNT(*) AS running_instances FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY region, COALESCE(tags->'service', tags->'team', 'unknown') HAVING SUM(vcpu_count) >= 16 ORDER BY running_vcpus DESC, region, owner OFFSET 0 LIMIT 40
# Expected Result

```json
[
  {
    "region": "us-east-1",
    "owner": "team-2",
    "running_vcpus": 96,
    "running_instances": 8
  },
  {
    "region": "us-east-1",
    "owner": "team-4",
    "running_vcpus": 96,
    "running_instances": 8
  },
  {
    "region": "us-west-2",
    "owner": "unknown",
    "running_vcpus": 96,
    "running_instances": 8
  },
  {
    "region": "eu-west-1",
    "owner": "ledger-service",
    "running_vcpus": 26,
    "running_instances": 3
  },
  {
    "region": "eu-west-1",
    "owner": "payment-service",
    "running_vcpus": 26,
    "running_instances": 3
  },
  {
    "region": "us-west-2",
    "owner": "auth-service",
    "running_vcpus": 26,
    "running_instances": 3
  },
  {
    "region": "us-west-2",
    "owner": "email-worker",
    "running_vcpus": 26,
    "running_instances": 3
  },
  {
    "region": "eu-west-1",
    "owner": "profile-service",
    "running_vcpus": 24,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "search-service",
    "running_vcpus": 24,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "shipping-service",
    "running_vcpus": 24,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "web-storefront",
    "running_vcpus": 24,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "inventory-service",
    "running_vcpus": 20,
    "running_instances": 3
  },
  {
    "region": "us-west-2",
    "owner": "shipping-service",
    "running_vcpus": 20,
    "running_instances": 3
  },
  {
    "region": "eu-west-1",
    "owner": "api-gateway",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "fulfillment-worker",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "order-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "recommendation-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "session-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-east-1",
    "owner": "billing-worker",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-east-1",
    "owner": "email-worker",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-east-1",
    "owner": "feed-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-east-1",
    "owner": "web-storefront",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-east-1",
    "owner": "wishlist-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "api-gateway",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "cart-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "checkout-ui",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "edge-proxy",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "feed-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "report-generator",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "us-west-2",
    "owner": "review-service",
    "running_vcpus": 18,
    "running_instances": 2
  },
  {
    "region": "eu-west-1",
    "owner": "cart-service",
    "running_vcpus": 16,
    "running_instances": 1
  },
  {
    "region": "eu-west-1",
    "owner": "fraud-scorer",
    "running_vcpus": 16,
    "running_instances": 1
  },
  {
    "region": "eu-west-1",
    "owner": "unknown",
    "running_vcpus": 16,
    "running_instances": 8
  },
  {
    "region": "eu-west-1",
    "owner": "worker-indexer",
    "running_vcpus": 16,
    "running_instances": 1
  },
  {
    "region": "us-east-1",
    "owner": "order-service",
    "running_vcpus": 16,
    "running_instances": 1
  },
  {
    "region": "us-east-1",
    "owner": "team-3",
    "running_vcpus": 16,
    "running_instances": 8
  },
  {
    "region": "us-east-1",
    "owner": "worker-indexer",
    "running_vcpus": 16,
    "running_instances": 1
  },
  {
    "region": "us-west-2",
    "owner": "recommendation-service",
    "running_vcpus": 16,
    "running_instances": 1
  }
]
```
