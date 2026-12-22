---
name: Datadog Bugfix - Series Cardinality Deduplication
description: Count unique metric tagsets independent of tag order
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Metric cardinality estimator treats same tagset in different orders as different series. Canonicalize tag order before deduplicating while preserving metric name.

# Files

```path=metrics/cardinality.py
def count_series(rows):
    return len({(row["metric"], tuple(row["tags"])) for row in rows})
```

```path=tests/test_cardinality.py
from metrics.cardinality import count_series


def test_tag_order_does_not_create_new_series():
    rows = [
        {"metric": "cpu", "tags": ["service:api", "env:prod"]},
        {"metric": "cpu", "tags": ["env:prod", "service:api"]},
        {"metric": "cpu", "tags": ["service:db", "env:prod"]},
    ]
    assert count_series(rows) == 2


def test_metric_name_remains_part_of_identity():
    rows = [
        {"metric": "cpu", "tags": ["service:api"]},
        {"metric": "memory", "tags": ["service:api"]},
    ]
    assert count_series(rows) == 2
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=metrics/cardinality.py
def count_series(rows):
    return len({(row["metric"], tuple(sorted(row["tags"]))) for row in rows})
```
