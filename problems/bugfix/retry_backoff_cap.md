---
name: Bugfix - Retry Backoff Missing Cap
description: Fix capped exponential backoff when jitter can exceed configured bounds.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

The HTTP client's retry logic uses exponential backoff with jitter but forgets to clamp the final wait time. On repeated failures or positive jitter the delay can exceed `max_backoff`; large negative jitter can produce a negative sleep. Apply jitter and clamp the final delay into the inclusive range from zero through `max_backoff` without changing the public API or tests.

# Files

```path=network/client.py
import random
import time


def fetch_with_retry(
    url, max_retries=3, base_backoff=1.0, max_backoff=8.0, jitter_ratio=0.25
):
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            # Simulated fetch
            if "fail" in url:
                raise ConnectionError("network error")
            return {"url": url, "status": 200}
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                delay = base_backoff * (2 ** attempt)
                delay *= 1 + random.uniform(-jitter_ratio, jitter_ratio)
                time.sleep(delay)
    raise last_error
```

```path=tests/test_client.py
from unittest.mock import patch
from network.client import fetch_with_retry


def test_backoff_does_not_exceed_max():
    sleeps = []

    def mock_sleep(seconds):
        sleeps.append(seconds)
        if seconds > 8.0:
            raise AssertionError(f"sleep {seconds} exceeds max_backoff=8.0")

    with patch("network.client.random.uniform", side_effect=[0, 0, -0.25, 0.25, 0.25]):
        with patch("time.sleep", mock_sleep):
            try:
                fetch_with_retry("fail", max_retries=5, base_backoff=2.0, max_backoff=8.0)
            except ConnectionError:
                pass

    assert sleeps == [2.0, 4.0, 6.0, 8.0, 8.0]


def test_backoff_does_not_become_negative():
    sleeps = []
    with patch("network.client.random.uniform", return_value=-2.0):
        with patch("time.sleep", sleeps.append):
            try:
                fetch_with_retry("fail", max_retries=1, jitter_ratio=2.0)
            except ConnectionError:
                pass

    assert sleeps == [0.0]


def test_successful_fetch_returns_data_without_sleeping():
    with patch("time.sleep") as sleep:
        assert fetch_with_retry("ok") == {"url": "ok", "status": 200}
    sleep.assert_not_called()
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=network/client.py
import random
import time


def fetch_with_retry(
    url, max_retries=3, base_backoff=1.0, max_backoff=8.0, jitter_ratio=0.25
):
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            # Simulated fetch
            if "fail" in url:
                raise ConnectionError("network error")
            return {"url": url, "status": 200}
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                delay = base_backoff * (2 ** attempt)
                delay *= 1 + random.uniform(-jitter_ratio, jitter_ratio)
                delay = max(0.0, min(delay, max_backoff))
                time.sleep(delay)
    raise last_error
```
