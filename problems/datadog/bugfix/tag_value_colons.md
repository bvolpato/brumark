---
name: Datadog Bugfix - Tag Values Containing Colons
description: Preserve colons inside Datadog tag values
type: bugfix
weight: 6.0
metadata:
  language: python
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Datadog tag values may contain colons, including URL tags. Parser currently crashes or truncates values. Split only on first colon and preserve bare tags with empty values.

# Files

```path=tags/parser.py
def parse_tags(tags):
    parsed = {}
    for tag in tags:
        key, value = tag.split(":")
        parsed[key] = value
    return parsed
```

```path=tests/test_parser.py
from tags.parser import parse_tags


def test_preserves_colons_inside_value():
    assert parse_tags(["url:https://example.test:8443/path"]) == {
        "url": "https://example.test:8443/path"
    }


def test_bare_tag_gets_empty_value():
    assert parse_tags(["service:api", "bare"]) == {"service": "api", "bare": ""}
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=tags/parser.py
def parse_tags(tags):
    parsed = {}
    for tag in tags:
        key, separator, value = tag.partition(":")
        parsed[key] = value if separator else ""
    return parsed
```
