import json
import sqlite3

import pytest

from src.database import BenchmarkDatabase
from src.evaluators.qa_evaluator import QAEvaluator
from src.problem_hash import problem_content_hash
from src.problem_loader import Problem, ProblemLoader
from src.problem_loader import TestCase as ProblemCase
from src.results_store import (
    acquire_results_lock,
    export_database,
    hydrate_database,
    load_results_database,
)
from scripts import regrade_results as regrade_module
from scripts.regrade_results import regrade_results


def _snapshot_files(results_dir):
    return {
        path.relative_to(results_dir).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(results_dir.rglob("*.json"))
    }


@pytest.mark.parametrize(
    "version,change_input,change_expected,answer,accepted",
    [
        ("legacy", False, False, "70+4.5", True),
        ("current", False, False, "70+4.5", False),
        ("missing", False, False, "70+4.5", False),
        ("legacy", True, False, "70+4.5", False),
        ("legacy", False, True, "70+4.5", False),
        ("legacy", False, False, "70-4.5", False),
    ],
)
def test_legacy_rubrics_are_versioned_and_do_not_relax_fresh_runs(
    tmp_path, monkeypatch, version, change_input, change_expected, answer, accepted
):
    problems = tmp_path / "problems"
    results = tmp_path / "results"
    _write_testcase_problem(problems, name="Legacy exact count")
    original = ProblemLoader(str(problems)).load_all_problems()[0]
    old_hash = problem_content_hash(original)
    path = problems / "qa" / "problem_one.md"
    text = path.read_text().replace("type: qa", "type: qa\nmetadata:\n  scoring: exact")
    if change_input:
        text = text.replace("Area?", "Different input?")
    if change_expected:
        text = text.replace("74.5", "74.6")
    path.write_text(text)
    current = ProblemLoader(str(problems)).load_all_problems()[0]
    monkeypatch.setattr(
        regrade_module,
        "LEGACY_QA_RUBRICS",
        {
            original.name: {
                "problem_content_hash": old_hash,
                "expected": ["74.5"],
                "alternatives": [["70+4.5"]],
                "reason": "Original format was ambiguous.",
            }
        },
    )
    response = json.dumps({"answers": [answer]})
    source_hash = old_hash if version == "legacy" else problem_content_hash(current)
    metadata = {
        "raw_prompt": "original prompt",
        "raw_response": response,
        "test_case_details_list": [{"input": original.test_cases[0].input}],
    }
    if version != "missing":
        metadata["problem_content_hash"] = source_hash
    db_path = tmp_path / "source.db"
    _seed_result(
        db_path,
        problem_name=original.name,
        response=response,
        passed=False,
        score=0.0,
        metadata=json.dumps(metadata),
    )
    export_database(str(db_path), str(results))
    for _ in range(2):
        regrade_results(
            results_dir=str(results),
            problems_dir=str(problems),
            write=True,
            evaluate=True,
        )
        with load_results_database(str(results)) as db:
            row = dict(db.get_run_results(db.get_all_runs()[0]["id"])[0])
        assert bool(row["passed"]) is accepted
        assert row["score"] == float(accepted)
        assert row["response"] == response
        updated = json.loads(row["metadata"])
        assert updated["raw_prompt"] == "original prompt"
        assert updated["raw_response"] == response
        assert updated["problem_content_hash"] == problem_content_hash(current)
        if accepted:
            assert updated[regrade_module.LEGACY_RUBRIC_HASH_KEY] == old_hash


def _write_problem(problems_dir, *, name="Problem One", weight=1.0):
    path = problems_dir / "qa" / "problem_one.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"""---
name: {name}
type: qa
weight: {weight}
---

# Problem

Question?

# Solution

right
""",
        encoding="utf-8",
    )


@pytest.mark.parametrize("name", sorted(regrade_module.LEGACY_QA_RUBRICS))
def test_clarified_corpus_rejects_legacy_interpretations_on_new_runs(name):
    problem = next(p for p in ProblemLoader().load_all_problems() if p.name == name)
    entry = regrade_module.LEGACY_QA_RUBRICS[name]
    answers = [case.expected_output.strip() for case in problem.test_cases]
    index = next(
        i for i, alternatives in enumerate(entry["alternatives"]) if alternatives
    )
    answers[index] = entry["alternatives"][index][0]
    response = json.dumps({"answers": answers})
    row = {
        "response": response,
        "metadata": json.dumps(
            {
                "problem_content_hash": problem_content_hash(problem),
                "test_case_details_list": [
                    {"input": str(case.input)} for case in problem.test_cases
                ],
            }
        ),
    }
    evaluated_problem, _ = regrade_module.legacy_qa_problem(problem, row)
    outcome = regrade_module.evaluate_stored_response(
        evaluated_problem, QAEvaluator(), response
    )
    assert outcome.passed is False
    assert outcome.score < 1.0


def _seed_result(
    db_path,
    *,
    model_name="test/model",
    problem_name="Problem One",
    weight=1.0,
    response="old expected",
    passed=True,
    score=1.0,
    error_message=None,
    metadata=None,
    problem_type="qa",
    category="qa",
    run_metadata=None,
):
    with BenchmarkDatabase(str(db_path)) as db:
        run_id = db.create_run(model_name, metadata=run_metadata)
        db.save_result(
            run_id,
            problem_name,
            problem_type,
            category,
            "old prompt",
            response,
            "old expected",
            passed,
            score=score,
            weight=weight,
            error_message=error_message,
            metadata=metadata,
        )
        db.recompute_run(run_id)


def _write_testcase_problem(problems_dir, *, name, scoring=None):
    path = problems_dir / "qa" / "problem_one.md"
    path.parent.mkdir(parents=True)
    metadata = f"\nmetadata:\n  scoring: {scoring}" if scoring else ""
    path.write_text(
        f"""---
name: {name}
type: qa{metadata}
---

# Problem

Question?

# Test Cases

## case_1
Area?
-->
74.5
""",
        encoding="utf-8",
    )


def _write_tools_problem(problems_dir, *, name):
    path = problems_dir / "tools" / "problem_one.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"""---
name: {name}
type: tools
metadata:
  tool_success:
    tool: guess_code
    argument: code
    result: "+++++"
---

# Problem

Find the code.

# Test Cases

```python
{{"target_code": "84520"}} --> "84520"
```
""",
        encoding="utf-8",
    )


def _write_judged_testcase_problem(problems_dir, *, name):
    path = problems_dir / "qa" / "problem_one.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"""---
name: {name}
type: qa
metadata:
  use_judge: true
  judge_weight: 1.0
---

# Problem

Identify the validation gap.

# Test Cases

## case_1
What validation is missing?
-->
semantic validation
""",
        encoding="utf-8",
    )


def _write_multi_judged_testcase_problem(problems_dir, *, name):
    path = problems_dir / "qa" / "problem_one.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"""---
name: {name}
type: qa
metadata:
  scoring: judge
---

# Problem

Identify each issue.

# Test Cases

## case_1
What validation is missing?
-->
semantic validation
environment-aware validation

## case_2
What rollout control is needed?
-->
safe rollback
""",
        encoding="utf-8",
    )


def _write_negative_instruction_problem(problems_dir, *, name):
    path = problems_dir / "qa" / "problem_one.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"""---
name: {name}
type: qa
metadata:
  scoring: judge
---

# Problem

Follow each instruction.

# Test Cases

## case_1
Write exactly 7 words about food without using the letter "e".
-->
Hot pasta with basil warms my soul
""",
        encoding="utf-8",
    )


def _write_datadog_problem(problems_dir):
    world_path = problems_dir / "datadog" / "worlds" / "base.yaml"
    world_path.parent.mkdir(parents=True)
    world_path.write_text(
        """version: 1
tables:
  aws.ec2_instance:
    columns:
      architecture: VARCHAR
      state: JSON
    rows:
      - architecture: arm64
        state: {name: running}
      - architecture: arm64
        state: {name: running}
      - architecture: x86_64
        state: {name: stopped}
""",
        encoding="utf-8",
    )
    problem_path = problems_dir / "datadog" / "public_ddsql" / "ec2.md"
    problem_path.parent.mkdir(parents=True)
    problem_path.write_text(
        """---
name: EC2 Query
description: Count running EC2 instances
type: datadog_query
query_kind: ddsql
world: ../worlds/base.yaml
---

# Problem

Return running instances by architecture.

# Solution

SELECT architecture, COUNT(*) AS running_instances FROM aws.ec2_instance WHERE json_extract_path_text(state, 'name') = 'running' GROUP BY architecture ORDER BY running_instances DESC

# Expected Result

```json
[
  {
    "architecture": "arm64",
    "running_instances": 2
  }
]
```
""",
        encoding="utf-8",
    )


def test_regrade_results_updates_weights_from_problem_corpus(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(db_path, weight=1.0)
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir, weight=2.5)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
    )

    assert stats.weight_changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT weight FROM results").fetchone()
    finally:
        conn.close()

    assert row[0] == 2.5


def test_regrade_results_can_target_wrapped_datadog_queries(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    query = (
        "SELECT architecture, COUNT(*) AS running_instances "
        "FROM aws.ec2_instance "
        "WHERE json_extract_path_text(state, 'name') = 'running' "
        "GROUP BY architecture ORDER BY running_instances DESC"
    )
    _seed_result(
        db_path,
        problem_name="EC2 Query",
        response=f"```sql\n{query}\n```",
        passed=False,
        score=0.0,
        problem_type="datadog_query",
        category="datadog",
    )
    export_database(str(db_path), str(results_dir))
    _write_datadog_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        nonperfect_only=True,
        improvements_only=True,
        wrapped_datadog_only=True,
    )

    assert stats.results == 1
    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (1, 1.0)
    details = json.loads(row[2])["datadog_query_execution"]
    assert details["candidate_query"] == query


def test_regrade_results_drops_removed_problem_rows(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(db_path, problem_name="Removed Problem")
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
    )

    assert stats.missing_problem == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        result_count = conn.execute("SELECT COUNT(*) FROM results").fetchone()[0]
        run = conn.execute("SELECT total_problems, score FROM runs").fetchone()
    finally:
        conn.close()

    assert result_count == 0
    assert run == (0, 0.0)


def test_regrade_results_write_is_idempotent(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(db_path, weight=1.0)
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir, weight=2.5)
    run_path = results_dir / "models" / "test" / "model" / "run.json"
    original_run = json.loads(run_path.read_text())

    regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
    )
    first = _snapshot_files(results_dir)
    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
    )

    assert stats.changed == 0
    assert _snapshot_files(results_dir) == first
    updated_run = json.loads(run_path.read_text())
    assert updated_run["completed_at"] == original_run["completed_at"]


def test_regrade_results_write_rejects_concurrent_snapshot_mutation(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(db_path)
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)

    with acquire_results_lock(str(results_dir)):
        with pytest.raises(RuntimeError, match="Another benchmark mutation"):
            regrade_results(
                results_dir=str(results_dir),
                problems_dir=str(problems_dir),
                write=True,
            )


def test_regrade_results_local_passes_only_uses_structured_answers_and_filters(
    tmp_path,
):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Fraction Problem",
        response='{"answers":["149/2"]}',
        passed=False,
        score=0.0,
        metadata=json.dumps(
            {
                "raw_prompt": "original prompt",
                "raw_response": '{"answers":["149/2"]}',
                "test_case_details_list": [],
                "openai_background": True,
                "provider_response": {"id": "original-response"},
            }
        ),
    )
    _seed_result(db_path, problem_name="Ignored Removed Problem")
    export_database(str(db_path), str(results_dir))
    _write_testcase_problem(problems_dir, name="Fraction Problem")

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        local_passes_only=True,
        model_names=("test/model",),
        problem_names=("Fraction Problem",),
    )

    assert stats.results == 1
    assert stats.regraded == 1
    assert stats.changed == 1
    assert stats.missing_problem == 0
    assert stats.skipped_judge == 0

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute(
            "SELECT passed, score, metadata, prompt FROM results WHERE problem_name = ?",
            ("Fraction Problem",),
        ).fetchone()
    finally:
        conn.close()

    assert row[0:2] == (1, 1.0)
    assert row[3] == "old prompt"
    metadata = json.loads(row[2])
    assert metadata["test_case_details_list"][0]["actual"] == "149/2"
    assert metadata["raw_prompt"] == "original prompt"
    assert metadata["raw_response"] == '{"answers":["149/2"]}'
    assert metadata["openai_background"] is True
    assert metadata["provider_response"] == {"id": "original-response"}
    problem = ProblemLoader(str(problems_dir)).load_all_problems()[0]
    assert metadata["problem_content_hash"] == problem_content_hash(problem)


@pytest.mark.parametrize("response", ['{"answers":["74.5"]}', "74.5"])
def test_regrade_results_keeps_incomplete_responses_retryable(tmp_path, response):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Incomplete Problem",
        response=response,
        passed=False,
        score=0.0,
        error_message="Incomplete response: max_output_tokens",
        metadata=json.dumps({"incomplete_reason": "max_output_tokens"}),
    )
    export_database(str(db_path), str(results_dir))
    _write_testcase_problem(problems_dir, name="Incomplete Problem")

    regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
    )

    with load_results_database(str(results_dir)) as db:
        row = dict(db.get_run_results(db.get_all_runs()[0]["id"])[0])
    assert row["passed"] == 0
    assert row["error_message"].startswith("Incomplete response: max_output_tokens")
    assert json.loads(row["metadata"])["incomplete_reason"] == "max_output_tokens"


def test_regrade_results_local_passes_only_skips_rows_that_need_judge(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["wrong"]}',
        passed=False,
        score=0.0,
    )
    export_database(str(db_path), str(results_dir))
    _write_testcase_problem(problems_dir, name="Judge Problem", scoring="judge")

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        local_passes_only=True,
    )

    assert stats.regraded == 0
    assert stats.skipped_judge == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score FROM results").fetchone()
    finally:
        conn.close()

    assert row == (0, 0.0)


def test_regrade_results_evaluates_null_content_errors_as_empty_response(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        response=None,
        passed=False,
        score=0.0,
        error_message=(
            "Unexpected error: the JSON object must be str, bytes or bytearray, "
            "not NoneType"
        ),
        metadata=json.dumps({"raw_response": None}),
    )
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
    )

    assert stats.skipped_missing_response == 0
    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute(
            "SELECT response, passed, score, error_message FROM results"
        ).fetchone()
    finally:
        conn.close()

    assert row[0] == ""
    assert row[1:3] == (0, 0.0)
    assert row[3] == "Expected one of: ['right'], Got: "


def test_regrade_results_evaluates_prior_empty_response_errors(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        response=None,
        passed=False,
        score=0.0,
        error_message=(
            "Passed 0/1 test cases.\n\nFailed test cases:\n"
            "  1. Test 1: got '', expected 'right'"
        ),
    )
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
    )

    assert stats.skipped_missing_response == 0
    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT response, error_message FROM results").fetchone()
    finally:
        conn.close()

    assert row == ("", "Expected one of: ['right'], Got: ")


@pytest.mark.parametrize("problem_types", [None, ["qa", "writing"], ["qa"]])
def test_regrade_results_allow_judge_scores_structured_answers(
    tmp_path, monkeypatch, problem_types
):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["environment-aware validation"]}',
        passed=False,
        score=0.0,
        run_metadata=json.dumps({"judge_model": "codex/gpt-5.4-mini:low"}),
    )
    export_database(str(db_path), str(results_dir))
    _write_judged_testcase_problem(problems_dir, name="Judge Problem")

    def judge_response(evaluator, *_args, **_kwargs):
        assert evaluator.judge_model == "anthropic/sonnet-5:low"
        return (
            True,
            0.9,
            None,
            {"reasoning": "Equivalent validation requirement."},
        )

    monkeypatch.setattr(QAEvaluator, "_judge_response", judge_response)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        allow_judge=True,
        judge_model="anthropic/sonnet-5:low",
        problem_types=problem_types,
    )

    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
        run_metadata = json.loads(
            conn.execute("SELECT metadata FROM runs").fetchone()[0]
        )
    finally:
        conn.close()

    assert row[0:2] == (1, 1.0)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["judge_details"]["reasoning"] == (
        "Equivalent validation requirement."
    )
    if problem_types == ["qa"]:
        assert run_metadata["judge_model"] == "codex/gpt-5.4-mini:low"
    else:
        assert run_metadata["judge_model"] == "anthropic/sonnet-5:low"
        assert run_metadata["original_judge_model"] == "codex/gpt-5.4-mini:low"


def test_regrade_results_allow_judge_skips_local_structured_match(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["semantic validation"]}',
        passed=False,
        score=0.0,
    )
    export_database(str(db_path), str(results_dir))
    _write_judged_testcase_problem(problems_dir, name="Judge Problem")

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("LLM judge should not be called for local match")

    monkeypatch.setattr(QAEvaluator, "_judge_response", fail_if_called)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        allow_judge=True,
    )

    assert stats.regraded == 1
    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (1, 1.0)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["judge_details"]["skipped"] is True


def test_regrade_results_local_passes_only_upgrades_semantic_datadog_query(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="EC2 Query",
        response=(
            "SELECT architecture, COUNT(1) AS running_instances "
            "FROM aws.ec2_instance "
            "WHERE json_extract_string(state, '$.name') = 'running' "
            "GROUP BY 1 ORDER BY 2 DESC"
        ),
        passed=False,
        score=0.0,
    )
    export_database(str(db_path), str(results_dir))
    _write_datadog_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        local_passes_only=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute(
            "SELECT problem_type, passed, score, metadata FROM results"
        ).fetchone()
    finally:
        conn.close()

    assert row[:3] == ("datadog_query", 1, 1.0)
    artifact = json.loads(row[3])["datadog_query_execution"]
    assert artifact["query_kind"] == "ddsql"
    assert artifact["actual_result"] == artifact["expected_result"]


def test_regrade_results_nonperfect_only_skips_perfect_rows(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        model_name="perfect/model",
        response="right",
        passed=True,
        score=1.0,
    )
    _seed_result(
        db_path,
        model_name="failed/model",
        response="wrong",
        passed=False,
        score=0.0,
    )
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        evaluate=True,
        local_passes_only=True,
        nonperfect_only=True,
    )

    assert stats.results == 1
    assert stats.skipped_perfect == 1
    assert stats.regraded == 1


def test_regrade_results_local_passes_only_keeps_nonpassing_rows_stable(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        response="wrong",
        passed=False,
        score=0.0,
        metadata=json.dumps({"kept": True}),
    )
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)
    before = _snapshot_files(results_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_passes_only=True,
        nonperfect_only=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 0
    assert stats.skipped_nonpassing == 1
    assert _snapshot_files(results_dir) == before


def test_regrade_results_filters_by_problem_type(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        model_name="qa/model",
        response="right",
        passed=False,
        score=0.0,
    )
    _seed_result(
        db_path,
        model_name="datadog/model",
        problem_name="Skipped Datadog",
        problem_type="datadog_query",
        category="datadog",
        response="SELECT 1",
        passed=False,
        score=0.0,
    )
    export_database(str(db_path), str(results_dir))
    _write_problem(problems_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_passes_only=True,
        nonperfect_only=True,
        problem_types=("qa",),
    )

    assert stats.results == 1
    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        rows = conn.execute(
            "SELECT model_name, passed, results.score "
            "FROM runs JOIN results ON runs.id = results.run_id "
            "ORDER BY model_name"
        ).fetchall()
    finally:
        conn.close()

    assert rows == [
        ("datadog/model", 0, 0.0),
        ("qa/model", 1, 1.0),
    ]


def test_regrade_results_improvements_only_preserves_prior_pass(tmp_path, monkeypatch):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["environment-aware validation"]}',
        passed=True,
        score=0.9,
    )
    export_database(str(db_path), str(results_dir))
    _write_judged_testcase_problem(problems_dir, name="Judge Problem")

    monkeypatch.setattr(
        QAEvaluator,
        "_judge_response",
        lambda *_args, **_kwargs: (
            False,
            0.8,
            None,
            {"reasoning": "Rejected on an accuracy criterion."},
        ),
    )

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        allow_judge=True,
        nonperfect_only=True,
        improvements_only=True,
    )

    assert stats.skipped_nonimproving == 1
    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()
    assert row[:2] == (1, 0.9)
    problem = ProblemLoader(str(problems_dir)).load_all_problems()[0]
    assert json.loads(row[2])["problem_content_hash"] == problem_content_hash(problem)


def test_regrade_results_local_match_improvements_preserve_prior_judge_scores(
    tmp_path,
):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response=("1. environment-aware validation\n---\n2. unsafe immediate rollout"),
        passed=False,
        score=0.25,
        metadata=json.dumps(
            {
                "test_case_details_list": [
                    {
                        "case_name": "Test 1",
                        "input": "What validation is missing?",
                        "expected": "semantic validation",
                        "all_expected": "semantic validation",
                        "actual": "environment-aware validation",
                        "passed": False,
                        "score": 0.0,
                        "judge_details": {"reasoning": "Stale rubric."},
                    },
                    {
                        "case_name": "Test 2",
                        "input": "What rollout control is needed?",
                        "expected": "safe rollback",
                        "all_expected": "safe rollback",
                        "actual": "unsafe immediate rollout",
                        "passed": False,
                        "score": 0.5,
                        "judge_details": {"reasoning": "Incomplete mitigation."},
                    },
                ]
            }
        ),
    )
    export_database(str(db_path), str(results_dir))
    _write_multi_judged_testcase_problem(problems_dir, name="Judge Problem")

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_match_improvements=True,
        nonperfect_only=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (0, 0.75)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["passed"] is True
    assert details[0]["score"] == 1.0
    assert details[0]["actual"] == "1. environment-aware validation"
    assert details[1]["passed"] is False
    assert details[1]["score"] == 0.5
    assert details[1]["judge_details"] == {"reasoning": "Incomplete mitigation."}

    second = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_match_improvements=True,
        nonperfect_only=True,
    )
    assert second.changed == 0


def test_regrade_results_refreshes_converted_rubric_for_skipped_rows(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _write_judged_testcase_problem(problems_dir, name="Judge Problem")
    original_problem = ProblemLoader(str(problems_dir)).load_all_problems()[0]
    original_hash = problem_content_hash(original_problem)
    problem_path = problems_dir / "qa" / "problem_one.md"
    problem_path.write_text(
        problem_path.read_text(encoding="utf-8").replace(
            "semantic validation\n", "semantic validation\naudited equivalent\n"
        ),
        encoding="utf-8",
    )
    current_problem = ProblemLoader(str(problems_dir)).load_all_problems()[0]
    response = "audited equivalent"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response=response,
        passed=True,
        score=1.0,
        metadata=json.dumps(
            {
                "problem_content_hash": original_hash,
                "test_case_details_list": [
                    {
                        "case_name": "Test 1",
                        "input": "What validation is missing?",
                        "expected": "semantic validation",
                        "all_expected": "semantic validation",
                        "actual": response,
                        "passed": True,
                        "score": 1.0,
                        "judge_details": {
                            "reasoning": "Local matcher bypassing judge during regrade.",
                            "skipped": True,
                        },
                    }
                ],
            }
        ),
    )
    export_database(str(db_path), str(results_dir))

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        local_match_improvements=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 1
    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT metadata FROM results").fetchone()
    finally:
        conn.close()
    metadata = json.loads(row[0])
    assert metadata["problem_content_hash"] == problem_content_hash(current_problem)
    assert metadata["test_case_details_list"][0]["all_expected"] == (
        "semantic validation\naudited equivalent"
    )


def test_regrade_results_local_match_improvements_keeps_nonimproving_rows_stable(
    tmp_path,
):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["wrong answer"]}',
        passed=False,
        score=0.25,
        metadata=json.dumps(
            {
                "test_case_details_list": [
                    {
                        "case_name": "Test 1",
                        "input": "What validation is missing?",
                        "expected": "semantic validation",
                        "all_expected": "semantic validation",
                        "actual": "wrong answer",
                        "passed": False,
                        "score": 0.25,
                        "judge_details": {"reasoning": "Still wrong."},
                    }
                ]
            }
        ),
    )
    export_database(str(db_path), str(results_dir))
    _write_judged_testcase_problem(problems_dir, name="Judge Problem")
    before = _snapshot_files(results_dir)

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_match_improvements=True,
        nonperfect_only=True,
    )

    assert stats.changed == 0
    assert stats.skipped_nonimproving == 1
    assert _snapshot_files(results_dir) == before


def test_regrade_results_normalizes_prior_accepted_judge_score(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["environment-aware validation"]}',
        passed=True,
        score=0.8,
        metadata=json.dumps(
            {
                "test_case_details_list": [
                    {
                        "case_name": "Test 1",
                        "input": "What validation is missing?",
                        "expected": "semantic validation",
                        "all_expected": "semantic validation",
                        "actual": "environment-aware validation",
                        "passed": True,
                        "score": 0.8,
                        "judge_details": None,
                    }
                ]
            }
        ),
    )
    export_database(str(db_path), str(results_dir))
    _write_judged_testcase_problem(problems_dir, name="Judge Problem")

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_match_improvements=True,
        nonperfect_only=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (1, 1.0)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["score"] == 1.0
    assert details[0]["judge_details"]["normalized_semantic_pass"] is True


def test_regrade_results_local_match_improvements_apply_case_constraints(
    tmp_path,
):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Negative Instructions",
        response="Tasty ham and pork fill our dish",
        passed=False,
        score=0.3,
        metadata=json.dumps(
            {
                "test_case_details_list": [
                    {
                        "case_name": "Test 1",
                        "input": (
                            "Write exactly 7 words about food without using "
                            'the letter "e".'
                        ),
                        "expected": "Hot pasta with basil warms my soul",
                        "all_expected": "Hot pasta with basil warms my soul",
                        "actual": "Tasty ham and pork fill our dish",
                        "passed": False,
                        "score": 0.3,
                        "judge_details": {"reasoning": "Stale rubric."},
                    }
                ]
            }
        ),
    )
    export_database(str(db_path), str(results_dir))
    _write_negative_instruction_problem(
        problems_dir,
        name="Negative Instructions",
    )

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        local_match_improvements=True,
        nonperfect_only=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (1, 1.0)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["passed"] is True
    assert details[0]["score"] == 1.0
    assert details[0]["judge_details"]["skipped"] is True


def test_regrade_results_downgrades_stored_low_accuracy_judge_pass(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Judge Problem",
        response='{"answers":["87.4"]}',
        passed=True,
        score=1.0,
        metadata=json.dumps(
            {
                "test_case_details_list": [
                    {
                        "case_name": "Test 1",
                        "input": "Average?",
                        "expected": "87.5",
                        "all_expected": "87.5",
                        "actual": "87.4",
                        "passed": True,
                        "score": 1.0,
                        "judge_details": {
                            "response": {
                                "accuracy": 2,
                                "completeness": 10,
                                "grammar": 10,
                                "formatting": 10,
                                "reasoning": "Calculation is incorrect.",
                            }
                        },
                    }
                ]
            }
        ),
    )
    export_database(str(db_path), str(results_dir))
    path = problems_dir / "qa" / "problem_one.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        """---
name: Judge Problem
type: qa
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
---

# Problem

Answer.

# Test Cases

## case_1
Average?
-->
87.5
""",
        encoding="utf-8",
    )

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
    )

    assert stats.regraded == 1
    assert stats.changed == 1

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (0, 0.0)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["passed"] is False
    assert details[0]["score"] == 0.0
    assert details[0]["judge_details"]["stored_judge_regrade"] == {
        "reasoning": "stored judge accuracy 20% < 80% threshold",
        "skipped_new_judge_call": True,
    }


def test_regrade_results_accepts_confirmed_tool_result_without_submit(tmp_path):
    db_path = tmp_path / "source.db"
    results_dir = tmp_path / "snapshots"
    problems_dir = tmp_path / "problems"
    _seed_result(
        db_path,
        problem_name="Confirmed Tool Answer",
        problem_type="tools",
        category="tools",
        response=(
            "User: Find the code.\n"
            "Assistant:\n"
            '[Call guess_code({"code":"84520"})]\n'
            "Tool guess_code returned: +++++"
        ),
        passed=False,
        score=0.0,
        error_message="Model exhausted maximum turns without submitting an answer.",
    )
    export_database(str(db_path), str(results_dir))
    _write_tools_problem(problems_dir, name="Confirmed Tool Answer")

    stats = regrade_results(
        results_dir=str(results_dir),
        problems_dir=str(problems_dir),
        write=True,
        evaluate=True,
        improvements_only=True,
        problem_types=("tools",),
    )

    assert stats.regraded == 1
    assert stats.changed == 1
    assert stats.skipped_tools == 0

    runtime_db = tmp_path / "runtime.db"
    hydrate_database(str(runtime_db), str(results_dir))
    conn = sqlite3.connect(runtime_db)
    try:
        row = conn.execute("SELECT passed, score, metadata FROM results").fetchone()
    finally:
        conn.close()

    assert row[:2] == (1, 1.0)
    details = json.loads(row[2])["test_case_details_list"]
    assert details[0]["actual"] == "84520"
    assert details[0]["passed"] is True


def test_legacy_alternates_apply_only_to_the_matching_source_hash(monkeypatch):
    problem = Problem(
        name="Problem One",
        description="",
        type="qa",
        category="qa",
        problem_text="Prompt",
        test_cases=[ProblemCase(name="case_1", input="Area?", expected_output="74.5")],
    )
    monkeypatch.setitem(
        regrade_module.LEGACY_QA_RUBRICS,
        problem.name,
        {
            "problem_content_hash": "first",
            "expected": ["74.5"],
            "alternatives": [["first-reading"]],
            "additional_sources": [
                {"problem_content_hash": "second", "alternatives": [["second-reading"]]}
            ],
        },
    )

    def accepted(source_hash, answer):
        row = {
            "response": json.dumps({"answers": [answer]}),
            "metadata": json.dumps(
                {
                    "problem_content_hash": source_hash,
                    "test_case_details_list": [{"input": "Area?"}],
                }
            ),
        }
        legacy, _ = regrade_module.legacy_qa_problem(problem, row)
        return answer in regrade_module._case_expected_answers(legacy.test_cases[0])

    assert accepted("second", "second-reading")
    assert not accepted("second", "first-reading")
    assert accepted("first", "first-reading")
    assert not accepted("unknown", "first-reading")
