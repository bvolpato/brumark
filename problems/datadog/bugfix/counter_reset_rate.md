---
name: Datadog Bugfix - Counter Reset Rate
description: Fix negative metric rates after counter resets
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Counter metrics can reset after process restarts. Current rate conversion emits negative rates. Treat a decrease as a reset and use current value as interval delta. Preserve timestamp filtering for non-increasing timestamps.

# Files

```path=metrics/rates.py
def calculate_rates(points):
    rates = []
    for (previous_ts, previous_value), (timestamp, value) in zip(points, points[1:]):
        elapsed = timestamp - previous_ts
        if elapsed <= 0:
            continue
        rates.append([timestamp, (value - previous_value) / elapsed])
    return rates
```

```path=tests/test_rates.py
from metrics.rates import calculate_rates


def test_counter_reset_uses_current_value_as_delta():
    assert calculate_rates([[0, 100], [60, 10], [120, 70]]) == [
        [60, 10 / 60],
        [120, 1.0],
    ]


def test_non_increasing_timestamp_is_skipped():
    assert calculate_rates([[0, 5], [0, 8], [30, 38]]) == [[30, 1.0]]
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=metrics/rates.py
def calculate_rates(points):
    rates = []
    for (previous_ts, previous_value), (timestamp, value) in zip(points, points[1:]):
        elapsed = timestamp - previous_ts
        if elapsed <= 0:
            continue
        delta = value - previous_value if value >= previous_value else value
        rates.append([timestamp, delta / elapsed])
    return rates
```
