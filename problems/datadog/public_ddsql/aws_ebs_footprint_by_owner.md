---
name: Public DDSQL - EBS Footprint by Owner
description: Generate a public DDSQL query that aggregates EBS storage footprint by owner tags
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
metadata:
  result_order_matters: false
---

# Problem

Write a public DDSQL query against `aws.ebs_volume` that summarizes EBS footprint by owner.

Define `owner` as `COALESCE(tags->'service', tags->'team', tags->'nodegroups.datadoghq.com/name', 'unknown')`. Return `owner`, `COUNT(*) AS volume_count`, `SUM(size) AS total_size_gb`, `SUM(COALESCE(iops, 0)) AS total_iops`, and `SUM(COALESCE(throughput, 0)) AS total_throughput`. Group by same owner expression, order by `total_size_gb DESC, owner`, and paginate with `OFFSET 0 LIMIT 50`.

# Solution

SELECT COALESCE(tags->'service', tags->'team', tags->'nodegroups.datadoghq.com/name', 'unknown') AS owner, COUNT(*) AS volume_count, SUM(size) AS total_size_gb, SUM(COALESCE(iops, 0)) AS total_iops, SUM(COALESCE(throughput, 0)) AS total_throughput FROM aws.ebs_volume GROUP BY COALESCE(tags->'service', tags->'team', tags->'nodegroups.datadoghq.com/name', 'unknown') ORDER BY total_size_gb DESC, owner OFFSET 0 LIMIT 50
# Expected Result

```json
[
  {
    "owner": "unknown",
    "volume_count": 12,
    "total_size_gb": 4050,
    "total_iops": 19000,
    "total_throughput": 1300
  },
  {
    "owner": "team-2",
    "volume_count": 6,
    "total_size_gb": 1950,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "ledger-service",
    "volume_count": 5,
    "total_size_gb": 1800,
    "total_iops": 7000,
    "total_throughput": 475
  },
  {
    "owner": "team-4",
    "volume_count": 6,
    "total_size_gb": 1650,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "order-service",
    "volume_count": 5,
    "total_size_gb": 1600,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "payment-service",
    "volume_count": 5,
    "total_size_gb": 1550,
    "total_iops": 7500,
    "total_throughput": 500
  },
  {
    "owner": "review-service",
    "volume_count": 4,
    "total_size_gb": 1550,
    "total_iops": 8000,
    "total_throughput": 525
  },
  {
    "owner": "pricing-service",
    "volume_count": 5,
    "total_size_gb": 1450,
    "total_iops": 7500,
    "total_throughput": 500
  },
  {
    "owner": "session-service",
    "volume_count": 4,
    "total_size_gb": 1400,
    "total_iops": 6000,
    "total_throughput": 375
  },
  {
    "owner": "notification-service",
    "volume_count": 4,
    "total_size_gb": 1375,
    "total_iops": 9500,
    "total_throughput": 450
  },
  {
    "owner": "recommendation-service",
    "volume_count": 5,
    "total_size_gb": 1300,
    "total_iops": 7000,
    "total_throughput": 475
  },
  {
    "owner": "report-generator",
    "volume_count": 5,
    "total_size_gb": 1300,
    "total_iops": 8000,
    "total_throughput": 525
  },
  {
    "owner": "fraud-scorer",
    "volume_count": 6,
    "total_size_gb": 1275,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "edge-proxy",
    "volume_count": 4,
    "total_size_gb": 1250,
    "total_iops": 5000,
    "total_throughput": 325
  },
  {
    "owner": "inventory-service",
    "volume_count": 4,
    "total_size_gb": 1225,
    "total_iops": 4500,
    "total_throughput": 525
  },
  {
    "owner": "catalog-service",
    "volume_count": 5,
    "total_size_gb": 1150,
    "total_iops": 9500,
    "total_throughput": 450
  },
  {
    "owner": "billing-worker",
    "volume_count": 5,
    "total_size_gb": 1125,
    "total_iops": 6000,
    "total_throughput": 650
  },
  {
    "owner": "checkout-service",
    "volume_count": 6,
    "total_size_gb": 1125,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "wishlist-service",
    "volume_count": 6,
    "total_size_gb": 1125,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "search-service",
    "volume_count": 4,
    "total_size_gb": 1100,
    "total_iops": 7000,
    "total_throughput": 275
  },
  {
    "owner": "checkout-ui",
    "volume_count": 5,
    "total_size_gb": 1075,
    "total_iops": 9500,
    "total_throughput": 450
  },
  {
    "owner": "api-gateway",
    "volume_count": 5,
    "total_size_gb": 1000,
    "total_iops": 6000,
    "total_throughput": 650
  },
  {
    "owner": "feed-service",
    "volume_count": 6,
    "total_size_gb": 975,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "fulfillment-worker",
    "volume_count": 4,
    "total_size_gb": 950,
    "total_iops": 6000,
    "total_throughput": 650
  },
  {
    "owner": "profile-service",
    "volume_count": 4,
    "total_size_gb": 950,
    "total_iops": 6000,
    "total_throughput": 450
  },
  {
    "owner": "cart-service",
    "volume_count": 5,
    "total_size_gb": 875,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "auth-service",
    "volume_count": 6,
    "total_size_gb": 825,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "worker-indexer",
    "volume_count": 5,
    "total_size_gb": 825,
    "total_iops": 7000,
    "total_throughput": 475
  },
  {
    "owner": "web-storefront",
    "volume_count": 5,
    "total_size_gb": 725,
    "total_iops": 8000,
    "total_throughput": 525
  },
  {
    "owner": "email-worker",
    "volume_count": 5,
    "total_size_gb": 625,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "team-3",
    "volume_count": 6,
    "total_size_gb": 600,
    "total_iops": 9500,
    "total_throughput": 650
  },
  {
    "owner": "shipping-service",
    "volume_count": 5,
    "total_size_gb": 575,
    "total_iops": 7500,
    "total_throughput": 500
  },
  {
    "owner": "team-0",
    "volume_count": 1,
    "total_size_gb": 50,
    "total_iops": 0,
    "total_throughput": 0
  }
]
```
