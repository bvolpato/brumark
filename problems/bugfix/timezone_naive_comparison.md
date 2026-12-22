---
name: Bugfix - Timezone Naive Comparison
description: Fix UTC store-hour checks across naive and offset-aware datetimes.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

The event scheduler compares a user's booking time against UTC store hours using local clock fields. Offset-aware inputs must be converted to UTC before deriving store boundaries. Naive inputs are documented as UTC. Non-positive durations are invalid. Fix the overlap check without changing the tests.

# Files

```path=scheduler/events.py
from datetime import timedelta


STORE_OPENS_HOUR = 9   # 09:00 UTC
STORE_CLOSES_HOUR = 17  # 17:00 UTC


def event_fits_store_hours(start, duration_minutes):
    end = start + timedelta(minutes=duration_minutes)
    opens = start.replace(hour=STORE_OPENS_HOUR, minute=0, second=0, microsecond=0)
    closes = start.replace(hour=STORE_CLOSES_HOUR, minute=0, second=0, microsecond=0)
    return start >= opens and end <= closes
```

```path=tests/test_events.py
from datetime import datetime, timedelta, timezone
from scheduler.events import event_fits_store_hours


def test_aware_datetime_in_utc_fits():
    start = datetime(2024, 6, 1, 10, 0, tzinfo=timezone.utc)
    assert event_fits_store_hours(start, 120) is True


def test_offset_aware_datetime_is_converted_to_utc():
    east = timezone(timedelta(hours=3))
    start = datetime(2024, 6, 1, 13, 0, tzinfo=east)
    assert event_fits_store_hours(start, 120) is True


def test_offset_aware_datetime_outside_utc_hours_is_rejected():
    west = timezone(timedelta(hours=-7))
    start = datetime(2024, 6, 1, 17, 30, tzinfo=west)
    assert event_fits_store_hours(start, 30) is False


def test_aware_datetime_too_long_does_not_fit():
    start = datetime(2024, 6, 1, 10, 0, tzinfo=timezone.utc)
    assert event_fits_store_hours(start, 480) is False


def test_naive_datetime_treated_as_utc():
    start = datetime(2024, 6, 1, 10, 0)
    assert event_fits_store_hours(start, 120) is True


def test_naive_datetime_after_closing_rejected():
    start = datetime(2024, 6, 1, 16, 30)
    assert event_fits_store_hours(start, 120) is False


def test_exact_closing_boundary_fits():
    start = datetime(2024, 6, 1, 16, 45)
    assert event_fits_store_hours(start, 15) is True


def test_non_positive_duration_is_rejected():
    start = datetime(2024, 6, 1, 10, 0)
    assert event_fits_store_hours(start, 0) is False
    assert event_fits_store_hours(start, -15) is False
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=scheduler/events.py
from datetime import datetime, timedelta, timezone


STORE_OPENS_HOUR = 9   # 09:00 UTC
STORE_CLOSES_HOUR = 17  # 17:00 UTC


def event_fits_store_hours(start, duration_minutes):
    if duration_minutes <= 0:
        return False
    start_utc = (
        start.replace(tzinfo=timezone.utc)
        if start.tzinfo is None
        else start.astimezone(timezone.utc)
    )
    end_utc = start_utc + timedelta(minutes=duration_minutes)
    opens = start_utc.replace(hour=STORE_OPENS_HOUR, minute=0, second=0, microsecond=0)
    closes = start_utc.replace(hour=STORE_CLOSES_HOUR, minute=0, second=0, microsecond=0)
    return start_utc >= opens and end_utc <= closes
```
