---
name: Datadog Bugfix - Inclusive Log Window
description: Include log events exactly at query window boundaries
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Log query windows are inclusive at both boundaries. Current filter drops events exactly at end timestamp. Fix boundary check without including later events.

# Files

```path=logs/windows.py
def filter_logs(events, start_ts, end_ts):
    return [
        event
        for event in events
        if start_ts <= event["timestamp"] < end_ts
    ]
```

```path=tests/test_windows.py
from logs.windows import filter_logs


def test_includes_both_boundaries():
    events = [{"timestamp": 10}, {"timestamp": 20}, {"timestamp": 21}]
    assert filter_logs(events, 10, 20) == [{"timestamp": 10}, {"timestamp": 20}]


def test_excludes_outside_window():
    events = [{"timestamp": 9}, {"timestamp": 10}, {"timestamp": 20}, {"timestamp": 21}]
    assert filter_logs(events, 10, 20) == [{"timestamp": 10}, {"timestamp": 20}]
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=logs/windows.py
def filter_logs(events, start_ts, end_ts):
    return [
        event
        for event in events
        if start_ts <= event["timestamp"] <= end_ts
    ]
```
