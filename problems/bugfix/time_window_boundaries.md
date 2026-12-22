---
name: Bugfix - Time Window Boundaries
description: Fix inclusive event aggregation at exact and partial minute boundaries.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

Metrics dashboards are missing events that land exactly at the inclusive right edge of a requested time range. Buckets are one minute wide and keyed by the bucket start timestamp. Events after the requested end must still be excluded, including events in the same minute bucket. Fix the implementation without changing the public function signature.

# Files

```path=analytics/windows.py
from collections import defaultdict


def count_events_by_minute(events, start_ts, end_ts):
    counts = defaultdict(int)
    for event in events:
        ts = event["timestamp"]
        if ts < start_ts or ts >= end_ts:
            continue
        bucket = ts - (ts % 60)
        counts[bucket] += 1
    return dict(counts)
```

```path=tests/test_windows.py
from analytics.windows import count_events_by_minute


def test_includes_event_at_end_boundary():
    events = [
        {"timestamp": 120, "id": "a"},
        {"timestamp": 179, "id": "b"},
        {"timestamp": 180, "id": "c"},
    ]
    assert count_events_by_minute(events, 120, 180) == {120: 2, 180: 1}


def test_excludes_before_start_and_after_end():
    events = [
        {"timestamp": 59, "id": "too-old"},
        {"timestamp": 60, "id": "first"},
        {"timestamp": 121, "id": "second"},
        {"timestamp": 181, "id": "too-new"},
    ]
    assert count_events_by_minute(events, 60, 180) == {60: 1, 120: 1}


def test_partial_minute_end_includes_only_requested_seconds():
    events = [
        {"timestamp": 121, "id": "first"},
        {"timestamp": 149, "id": "last-included"},
        {"timestamp": 150, "id": "too-new"},
        {"timestamp": 179, "id": "same-bucket-too-new"},
    ]
    assert count_events_by_minute(events, 121, 149) == {120: 2}


def test_unsorted_events_are_bucketed_normally():
    events = [
        {"timestamp": 240, "id": "right-edge"},
        {"timestamp": 181, "id": "first"},
        {"timestamp": 239, "id": "second"},
    ]
    assert count_events_by_minute(events, 181, 240) == {180: 2, 240: 1}


def test_inverted_range_returns_empty_dict():
    assert count_events_by_minute([{"timestamp": 100}], 120, 60) == {}


def test_empty_range_returns_empty_dict():
    assert count_events_by_minute([{"timestamp": 10}], 60, 120) == {}
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=analytics/windows.py
from collections import defaultdict


def count_events_by_minute(events, start_ts, end_ts):
    counts = defaultdict(int)
    for event in events:
        ts = event["timestamp"]
        if ts < start_ts or ts > end_ts:
            continue
        bucket = ts - (ts % 60)
        counts[bucket] += 1
    return dict(counts)
```
