---
name: Bugfix - Cache Key Normalization
description: Fix unstable and unescaped API cache keys across equivalent query parameters.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

The API cache misses when callers pass equivalent query parameters in different insertion orders. Optional parameters with `None` should not affect the cache key. List values must expand into repeated query parameters while preserving list order. Keys and values require standard URL encoding. Fix the implementation without changing the tests.

# Files

```path=inventory/cache.py
def make_cache_key(params):
    parts = []
    for key, value in params.items():
        parts.append(f"{key}={value}")
    return "&".join(parts)
```

```path=tests/test_cache.py
from inventory.cache import make_cache_key


def test_key_does_not_depend_on_input_order():
    left = make_cache_key({"page": 2, "q": "milk", "sort": "price"})
    right = make_cache_key({"sort": "price", "q": "milk", "page": 2})
    assert left == right
    assert left == "page=2&q=milk&sort=price"


def test_none_values_are_ignored():
    assert make_cache_key({"q": "tea", "page": None, "sort": "name"}) == "q=tea&sort=name"


def test_false_and_zero_are_kept():
    assert make_cache_key({"available": False, "page": 0}) == "available=False&page=0"


def test_list_values_expand_in_order():
    params = {"tag": ["red blue", "x/y"], "q": "milk tea"}
    assert make_cache_key(params) == "q=milk+tea&tag=red+blue&tag=x%2Fy"


def test_reserved_characters_are_encoded():
    assert make_cache_key({"next": "/items?a=1&b=2"}) == "next=%2Fitems%3Fa%3D1%26b%3D2"
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=inventory/cache.py
from urllib.parse import urlencode


def make_cache_key(params):
    items = [(key, params[key]) for key in sorted(params) if params[key] is not None]
    return urlencode(items, doseq=True)
```
