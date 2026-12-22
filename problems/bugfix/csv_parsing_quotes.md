---
name: Bugfix - CSV Parsing Without Quoting
description: Fix a naive CSV parser across quoting, escaped quotes, empty fields, and malformed records.
type: bugfix
weight: 8.0
metadata:
  language: python
  timeout: 60
---

# Problem

The ingest pipeline's single-record CSV parser splits every line on commas, which corrupts quoted fields. Fix `parse_line` so it follows standard CSV quoting rules, including doubled quotes inside quoted fields, empty fields, and malformed quote rejection. Inputs contain one record and no embedded newlines. Do not change the tests.

# Files

```path=ingest/csv_parser.py
def parse_line(line):
    return line.split(",")
```

```path=tests/test_csv_parser.py
import csv
import pytest
from ingest.csv_parser import parse_line


def test_simple_fields():
    assert parse_line("a,b,c") == ["a", "b", "c"]


def test_quoted_field_with_comma():
    assert parse_line('a,"b,c",d') == ["a", "b,c", "d"]


def test_quoted_field_with_trailing_comma():
    assert parse_line('a,"b,c",') == ["a", "b,c", ""]


def test_leading_quoted_field():
    assert parse_line('"x,y",z') == ["x,y", "z"]


def test_escaped_double_quote():
    assert parse_line('a,"say ""hello""",z') == ["a", 'say "hello"', "z"]


def test_quoted_and_unquoted_empty_fields():
    assert parse_line(',"",') == ["", "", ""]


def test_spaces_outside_quotes_are_preserved():
    assert parse_line("a, b ,c") == ["a", " b ", "c"]


def test_unclosed_quote_is_rejected():
    with pytest.raises(csv.Error):
        parse_line('a,"broken')


def test_empty_line():
    assert parse_line("") == [""]
```

# Tests

```bash
{python} -m pytest -q
```

# Solution

```path=ingest/csv_parser.py
import csv


def parse_line(line):
    if line == "":
        return [""]
    return next(csv.reader([line], strict=True))
```
