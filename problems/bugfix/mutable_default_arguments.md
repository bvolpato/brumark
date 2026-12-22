---
name: Bugfix - Mutable Default Arguments
description: Fix shared mutable defaults and caller-owned collection mutation.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

Utility helpers for collecting and grouping items are sharing state across unrelated calls because of mutable default arguments. They also mutate caller-owned collections and retain aliases to nested values. Fix the functions so each result is independent without changing the tests.

# Files

```path=utils/collection_helpers.py
def add_to_group(item, group=[]):
    group.append(item)
    return group


def build_metadata(base=None, extra={}):
    if base is None:
        base = {}
    extra.update(base)
    return extra
```

```path=tests/test_collection_helpers.py
from utils.collection_helpers import add_to_group, build_metadata


def test_add_to_group_creates_independent_groups():
    g1 = add_to_group("a")
    g2 = add_to_group("b")
    assert g1 == ["a"]
    assert g2 == ["b"]


def test_add_to_group_accepts_explicit_group():
    original = ["y"]
    result = add_to_group("x", original)
    assert result == ["y", "x"]
    assert original == ["y"]


def test_build_metadata_creates_independent_dicts():
    m1 = build_metadata({"key": "val1"})
    m2 = build_metadata({"key": "val2"})
    assert m1 == {"key": "val1"}
    assert m2 == {"key": "val2"}


def test_build_metadata_merges_base_into_extra():
    base = {"a": 1, "labels": ["base"]}
    extra = {"b": 2, "labels": ["extra"]}
    result = build_metadata(base, extra)
    result["labels"].append("result-only")
    assert result == {"a": 1, "b": 2, "labels": ["base", "result-only"]}
    assert base == {"a": 1, "labels": ["base"]}
    assert extra == {"b": 2, "labels": ["extra"]}
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=utils/collection_helpers.py
from copy import deepcopy


def add_to_group(item, group=None):
    result = [] if group is None else deepcopy(group)
    result.append(item)
    return result


def build_metadata(base=None, extra=None):
    result = deepcopy(extra) if extra is not None else {}
    if base is not None:
        result.update(deepcopy(base))
    return result
```
