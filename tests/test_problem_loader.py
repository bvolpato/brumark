from src.problem_loader import ProblemLoader


def test_parse_adjacent_compact_test_cases_inside_code_block():
    loader = ProblemLoader()

    test_cases = loader._parse_test_cases(
        """```python
"abc" --> "cba"
"racecar" --> "racecar"
```"""
    )

    assert [(case.input, case.expected_output) for case in test_cases] == [
        ("abc", "cba"),
        ("racecar", "racecar"),
    ]


def test_parse_adjacent_compact_test_cases_with_multiline_output():
    loader = ProblemLoader()

    test_cases = loader._parse_test_cases(
        """```python
"cat" -->
"CAT"
"dog" --> "DOG"
```"""
    )

    assert [(case.input, case.expected_output) for case in test_cases] == [
        ("cat", "CAT"),
        ("dog", "DOG"),
    ]


def test_parse_compact_test_case_allows_arrow_in_expected_output():
    loader = ProblemLoader()

    test_cases = loader._parse_test_cases(
        """```python
"plain" --> "text --> with arrow"
```"""
    )

    assert [(case.input, case.expected_output) for case in test_cases] == [
        ("plain", "text --> with arrow"),
    ]


def test_legacy_detection_uses_current_duplicate_header():
    loader = ProblemLoader()

    test_cases = loader._parse_test_cases(
        """## Test
ignored --> ignored

## Test
### Input
"abc"

### Expected Output
"ABC"
"""
    )

    assert [(case.name, case.input, case.expected_output) for case in test_cases] == [
        ("Test", "abc", "ABC"),
    ]


def test_metadata_comment_inside_test_cases_does_not_start_new_section():
    loader = ProblemLoader()

    sections = loader._parse_sections(
        """# Problem
Question.

# Test Cases

## case_1
What is approximate pi?
-->
3.14
# metadata: numeric_approximation

## case_2
What is 2 + 2?
-->
4
"""
    )
    test_cases = loader._parse_test_cases(sections["Test Cases"], parse_values=False)

    assert len(test_cases) == 2
    assert test_cases[0].metadata == {"numeric_approximation": True}
    assert test_cases[1].input == "What is 2 + 2?"


def test_test_case_metadata_comment_accepts_structured_mapping():
    loader = ProblemLoader()

    test_cases = loader._parse_test_cases(
        """## case_1
Write exactly seven words without e.
-->
Hot pasta with basil warms my soul
# metadata: {"constraints": {"word_count": 7, "forbidden_strings": ["e"]}}
""",
        parse_values=False,
    )

    assert test_cases[0].metadata == {
        "constraints": {
            "word_count": 7,
            "forbidden_strings": ["e"],
        }
    }


def test_multiline_fenced_input_preserves_leading_spaces_and_blank_lines():
    loader = ProblemLoader()

    test_cases = loader._parse_test_cases(
        """## case_1
```text
  *

***
```
-->
value
""",
        parse_values=False,
    )

    assert test_cases[0].input == "  *\n\n***"


def test_load_problem_prepends_inherited_folder_instructions(tmp_path):
    (tmp_path / "_instructions.md").write_text("Root instructions.", encoding="utf-8")
    category = tmp_path / "public_ddsql"
    category.mkdir()
    (category / "_instructions.md").write_text(
        "DDSQL instructions.", encoding="utf-8"
    )
    problem_file = category / "query.md"
    problem_file.write_text(
        """---
name: Query
description: Generate query
type: exact
---

# Problem

Return query.

# Solution

SELECT 1
""",
        encoding="utf-8",
    )

    problem = ProblemLoader(str(tmp_path)).load_problem(problem_file)

    assert problem.problem_text == (
        "Root instructions.\n\nDDSQL instructions.\n\n---\n\nReturn query."
    )


def test_load_all_problems_skips_folder_instructions(tmp_path):
    (tmp_path / "_instructions.md").write_text("Shared instructions.", encoding="utf-8")
    (tmp_path / "query.md").write_text(
        """---
name: Query
description: Generate query
type: exact
---

# Problem

Return query.

# Solution

SELECT 1
""",
        encoding="utf-8",
    )

    problems = ProblemLoader(str(tmp_path)).load_all_problems()

    assert [problem.name for problem in problems] == ["Query"]


def test_metric_tasks_share_cache_sized_world_contract_prefix():
    problems = [
        problem
        for problem in ProblemLoader("problems").load_all_problems()
        if problem.type == "datadog_query" and problem.query_kind == "metrics"
    ]
    prefixes = {
        problem.problem_text.rsplit("\n\n---\n\n", 1)[0] for problem in problems
    }

    assert len(prefixes) == 1
    prefix = prefixes.pop()
    assert len(prefix.split()) >= 800
    assert "production\" and \"production scopes\" mean `env:prod`" in prefix
    assert "EU production scopes\" mean both `env:prod` and `datacenter:eu*`" in prefix
    assert "Do not replace `count:` with `sum:` plus `.as_count()`" in prefix


def test_load_problem_resolves_datadog_world_relative_to_problem(tmp_path):
    category = tmp_path / "metrics"
    category.mkdir()
    worlds = tmp_path / "worlds"
    worlds.mkdir()
    world = worlds / "base.yaml"
    world.write_text("version: 1\n", encoding="utf-8")
    problem_file = category / "query.md"
    problem_file.write_text(
        """---
name: Query
description: Generate query
type: datadog_query
query_kind: metrics
world: ../worlds/base.yaml
---

# Problem

Return query.

# Solution

avg:system.cpu.user{*} by {host}

# Expected Result

```json
[
  {
    "tags": {
      "host": "api-a"
    },
    "points": [
      [0, 10.0]
    ]
  }
]
```
""",
        encoding="utf-8",
    )

    problem = ProblemLoader(str(tmp_path)).load_problem(problem_file)

    assert problem.query_kind == "metrics"
    assert problem.world_path == str(world.resolve())
    assert problem.expected_result == [
        {"tags": {"host": "api-a"}, "points": [[0, 10.0]]}
    ]
