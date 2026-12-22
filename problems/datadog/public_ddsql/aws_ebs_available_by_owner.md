---
name: Public DDSQL - Available EBS Volumes by Owner
description: Generate a public DDSQL ownership query for unattached EBS volumes
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ebs_volume` for unattached volumes. Define `owner` as `COALESCE(tags->'service', tags->'team', 'unknown')`. Return `owner`, `COUNT(*) AS volume_count`, and `SUM(size) AS total_size_gb`. Require `state = 'available'`. Group by same owner expression, order by `total_size_gb DESC, owner`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT COALESCE(tags->'service', tags->'team', 'unknown') AS owner, COUNT(*) AS volume_count, SUM(size) AS total_size_gb FROM aws.ebs_volume WHERE state = 'available' GROUP BY COALESCE(tags->'service', tags->'team', 'unknown') ORDER BY total_size_gb DESC, owner OFFSET 0 LIMIT 50

# Expected Result

```json
[
  {
    "owner": "edge-proxy",
    "volume_count": 2,
    "total_size_gb": 600
  },
  {
    "owner": "inventory-service",
    "volume_count": 2,
    "total_size_gb": 600
  },
  {
    "owner": "pricing-service",
    "volume_count": 2,
    "total_size_gb": 600
  },
  {
    "owner": "search-service",
    "volume_count": 2,
    "total_size_gb": 600
  },
  {
    "owner": "api-gateway",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "checkout-service",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "fraud-scorer",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "order-service",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "payment-service",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "report-generator",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "wishlist-service",
    "volume_count": 2,
    "total_size_gb": 400
  },
  {
    "owner": "ledger-service",
    "volume_count": 1,
    "total_size_gb": 350
  },
  {
    "owner": "notification-service",
    "volume_count": 1,
    "total_size_gb": 350
  },
  {
    "owner": "review-service",
    "volume_count": 1,
    "total_size_gb": 350
  },
  {
    "owner": "session-service",
    "volume_count": 1,
    "total_size_gb": 350
  },
  {
    "owner": "billing-worker",
    "volume_count": 1,
    "total_size_gb": 250
  },
  {
    "owner": "catalog-service",
    "volume_count": 1,
    "total_size_gb": 250
  },
  {
    "owner": "profile-service",
    "volume_count": 1,
    "total_size_gb": 250
  },
  {
    "owner": "recommendation-service",
    "volume_count": 1,
    "total_size_gb": 250
  },
  {
    "owner": "shipping-service",
    "volume_count": 2,
    "total_size_gb": 200
  },
  {
    "owner": "worker-indexer",
    "volume_count": 2,
    "total_size_gb": 200
  },
  {
    "owner": "auth-service",
    "volume_count": 1,
    "total_size_gb": 150
  },
  {
    "owner": "cart-service",
    "volume_count": 1,
    "total_size_gb": 150
  },
  {
    "owner": "email-worker",
    "volume_count": 1,
    "total_size_gb": 150
  },
  {
    "owner": "feed-service",
    "volume_count": 1,
    "total_size_gb": 150
  },
  {
    "owner": "web-storefront",
    "volume_count": 1,
    "total_size_gb": 150
  },
  {
    "owner": "checkout-ui",
    "volume_count": 1,
    "total_size_gb": 50
  },
  {
    "owner": "fulfillment-worker",
    "volume_count": 1,
    "total_size_gb": 50
  },
  {
    "owner": "team-0",
    "volume_count": 1,
    "total_size_gb": 50
  }
]
```
