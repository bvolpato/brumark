from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import time

from src.evaluators.datadog_query_evaluator import (
    DatadogQueryEvaluator,
    DatadogWorld,
    _results_equal,
)
from src.problem_loader import ProblemLoader


PROBLEMS_DIR = Path("problems")


def _problem(name):
    return next(
        problem
        for problem in ProblemLoader(str(PROBLEMS_DIR)).load_all_problems()
        if problem.name == name
    )


def test_ddsql_evaluator_accepts_semantically_equivalent_query():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")
    response = (
        "SELECT architecture, COUNT(1) AS running_instances "
        "FROM aws.ec2_instance "
        "WHERE json_extract_string(state, '$.name') = 'running' "
        "GROUP BY 1 ORDER BY 2 DESC OFFSET 0 LIMIT 20"
    )

    passed, error, score, details = DatadogQueryEvaluator().evaluate(problem, response)

    assert (passed, error, score) == (True, "", 1.0)
    assert details["candidate_query"] == response
    assert details["actual_result"] == details["expected_result"]


def test_ddsql_evaluator_accepts_semantically_equivalent_cte():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")
    response = (
        "WITH running AS ("
        "SELECT architecture FROM aws.ec2_instance "
        "WHERE json_extract_string(state, '$.name') = 'running'"
        ") "
        "SELECT architecture, COUNT(*) AS running_instances FROM running "
        "GROUP BY architecture ORDER BY running_instances DESC OFFSET 0 LIMIT 20"
    )

    assert DatadogQueryEvaluator().evaluate(problem, response)[:3] == (True, "", 1.0)


def test_ddsql_evaluator_ignores_result_row_order_by_default():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")
    response = (
        "SELECT architecture, COUNT(*) AS running_instances "
        "FROM aws.ec2_instance "
        "WHERE json_extract_path_text(state, 'name') = 'running' "
        "GROUP BY architecture ORDER BY running_instances ASC"
    )

    passed, error, score, details = DatadogQueryEvaluator().evaluate(problem, response)

    assert (passed, error, score) == (True, "", 1.0)
    assert details["result_order_matters"] is False
    assert details["actual_result"] == list(reversed(details["expected_result"]))


def test_ddsql_evaluator_enforces_result_row_order_when_explicitly_requested():
    problem = replace(
        _problem("Public DDSQL - Running EC2 Instances by Architecture"),
        metadata={"result_order_matters": True},
    )
    response = (
        "SELECT architecture, COUNT(*) AS running_instances "
        "FROM aws.ec2_instance "
        "WHERE json_extract_path_text(state, 'name') = 'running' "
        "GROUP BY architecture ORDER BY running_instances ASC"
    )

    passed, error, score, details = DatadogQueryEvaluator().evaluate(problem, response)

    assert passed is False
    assert "Query results did not match expected result" in error
    assert score == 0.0
    assert details["result_order_matters"] is True


def test_ddsql_evaluator_rejects_wrong_result():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")
    response = (
        "SELECT architecture, COUNT(*) AS running_instances "
        "FROM aws.ec2_instance "
        "WHERE json_extract_path_text(state, 'name') = 'stopped' "
        "GROUP BY architecture ORDER BY running_instances DESC OFFSET 0 LIMIT 20"
    )

    passed, error, score, details = DatadogQueryEvaluator().evaluate(problem, response)

    assert passed is False
    assert "Query results did not match expected result" in error
    assert score == 0.0
    assert details["actual_result"] != details["expected_result"]


def test_ddsql_evaluator_rejects_duckdb_file_reader():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")

    passed, error, score, details = DatadogQueryEvaluator().evaluate(
        problem, "SELECT * FROM read_csv_auto('/etc/passwd')"
    )

    assert passed is False
    assert error == "DDSQL function is not allowed: read_csv_auto"
    assert score == 0.0
    assert details["execution_error"] == error


def test_ddsql_evaluator_accepts_supported_public_table_function_aliases():
    problem = _problem("Public DDSQL - Span Latency Percentiles by Service")
    response = (
        'SELECT service, APPROX_PERCENTILE("@duration", 0.50) AS p50_duration_ns, '
        'APPROX_PERCENTILE("@duration", 0.95) AS p95_duration_ns, '
        'APPROX_PERCENTILE("@duration", 0.99) AS p99_duration_ns, '
        "COUNT(*) AS span_count "
        "FROM dd.spans(columns => ARRAY['timestamp','service','@duration'], "
        "filter => 'service:*', from_timestamp => NOW() - INTERVAL '1 hour', "
        'to_timestamp => NOW()) AS spans(timestamp TIMESTAMP, service VARCHAR, "@duration" DECIMAL) '
        "WHERE service IS NOT NULL GROUP BY service "
        "ORDER BY p95_duration_ns DESC, service OFFSET 0 LIMIT 50"
    )

    assert DatadogQueryEvaluator().evaluate(problem, response)[:3] == (True, "", 1.0)


def test_ddsql_system_prompt_documents_table_function_contract():
    problem = _problem("Public DDSQL - Production Error Logs by Host")

    prompt = DatadogQueryEvaluator().get_system_prompt(problem)

    assert "columns => ARRAY['...']" in prompt
    assert "from_timestamp =>" in prompt
    assert "to_timestamp =>" in prompt
    assert "Do not use from =>, to =>" in prompt
    assert "AS (...) or AS alias(...)" in prompt


def test_table_function_problems_document_supported_named_arguments():
    problem_names = [
        "Public DDSQL - Production Error Logs by Host",
        "Public DDSQL - Error Logs by Message",
        "Public DDSQL - Slow Spans by Resource",
        "Public DDSQL - Error Spans by Service and Resource",
    ]

    for name in problem_names:
        problem_text = _problem(name).problem_text
        assert "columns => ARRAY[" in problem_text
        assert "filter =>" in problem_text
        assert "from_timestamp =>" in problem_text
        assert "to_timestamp =>" in problem_text


def test_metric_system_prompt_does_not_include_ddsql_table_function_contract():
    problem = _problem("Datadog Metrics - CPU User by Host")

    prompt = DatadogQueryEvaluator().get_system_prompt(problem)

    assert prompt == "Return only the requested Datadog query artifact."


def test_metric_evaluator_accepts_reference_and_rejects_wrong_aggregator():
    problem = _problem("Datadog Metrics - CPU User by Host")
    evaluator = DatadogQueryEvaluator()

    assert evaluator.evaluate(problem, problem.solution or "")[:3] == (True, "", 1.0)
    passed, error, score, _details = evaluator.evaluate(
        problem, "sum:system.cpu.user{*} by {host}"
    )

    assert passed is False
    assert "Query results did not match expected result" in error
    assert score == 0.0


def test_metric_evaluator_accepts_inline_code_wrapper():
    problem = _problem("Datadog Metrics - Canary Pods Running by Service")
    response = f"`{problem.solution}`"

    passed, error, score, details = DatadogQueryEvaluator().evaluate(
        problem, response
    )

    assert (passed, error, score) == (True, "", 1.0)
    assert details["candidate_query"] == problem.solution
    assert details["raw_candidate_query"] == response


def test_metric_evaluator_accepts_fenced_code_wrapper():
    problem = _problem("Datadog Metrics - Canary Pods Running by Service")
    response = f"```metrics\n{problem.solution}\n```"

    assert DatadogQueryEvaluator().evaluate(problem, response)[:3] == (
        True,
        "",
        1.0,
    )


def test_ddsql_evaluator_accepts_fenced_code_wrapper():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")
    response = f"```sql\n{problem.solution}\n```"

    assert DatadogQueryEvaluator().evaluate(problem, response)[:3] == (
        True,
        "",
        1.0,
    )


def test_query_evaluator_does_not_strip_mixed_markdown_or_prose():
    problem = _problem("Datadog Metrics - Canary Pods Running by Service")
    response = f"Query:\n```\n{problem.solution}\n```"

    passed, error, score, details = DatadogQueryEvaluator().evaluate(
        problem, response
    )

    assert passed is False
    assert score == 0.0
    assert details["candidate_query"] == response
    assert error


def test_metric_evaluator_accepts_advanced_filter_and_conjunction():
    problem = _problem("Datadog Metrics - Production Peak CPU by Service")
    response = (
        "max:system.cpu.user{env:prod AND service:*} "
        "by {service}.rollup(max, 300)"
    )

    assert DatadogQueryEvaluator().evaluate(problem, response)[:3] == (True, "", 1.0)
    assert DatadogWorld._parse_scope("service:research-and-development") == [
        ("service", "research-and-development")
    ]


def test_all_datadog_reference_queries_execute_against_hydrated_world():
    problems = [
        problem
        for problem in ProblemLoader(str(PROBLEMS_DIR)).load_all_problems()
        if problem.type == "datadog_query"
    ]

    assert len(problems) == 78
    for problem in problems:
        assert DatadogQueryEvaluator().evaluate(problem, problem.solution or "")[:3] == (
            True,
            "",
            1.0,
        )


def test_azure_power_state_reference_is_case_insensitive():
    problem = _problem("Public DDSQL - Azure Virtual Machines by Power State")

    passed, error, score, details = DatadogQueryEvaluator().evaluate(
        problem, problem.solution or ""
    )

    assert (passed, error, score) == (True, "", 1.0)
    assert {row["power_state"] for row in details["actual_result"]} == {
        "running",
        "stopped",
        "deallocated",
        "other",
    }


def test_large_generated_world_has_inventory_events_and_metric_scale():
    problem = _problem("Public DDSQL - Running EC2 Instances by Architecture")
    passed, _error, _score, details = DatadogQueryEvaluator().evaluate(
        problem, problem.solution or ""
    )

    assert passed is True
    assert details["world"]["profile"] == "operations_v1"
    assert details["world"]["table_rows"] == 1960
    assert details["world"]["metric_points"] == 4000


def test_metric_evaluator_executes_rate_and_rollup_chain():
    problem = _problem("Datadog Metrics - Production Network Ingress Rate by Service")

    passed, error, score, details = DatadogQueryEvaluator().evaluate(
        problem, problem.solution or ""
    )

    assert (passed, error, score) == (True, "", 1.0)
    assert details["actual_result"] == details["expected_result"]


def test_generated_world_reference_results_are_deterministic():
    problem = _problem("Public DDSQL - Production Error Log Messages by Service")
    evaluator = DatadogQueryEvaluator()

    first = evaluator.evaluate(problem, problem.solution or "")
    second = evaluator.evaluate(problem, problem.solution or "")

    assert first[:3] == (True, "", 1.0)
    assert second[:3] == (True, "", 1.0)
    assert first[3]["reference_result"] == second[3]["reference_result"]


def test_evaluator_rejects_drift_between_reference_query_and_declared_result():
    problem = replace(
        _problem("Public DDSQL - Running EC2 Instances by Architecture"),
        expected_result=[],
    )

    passed, error, score, details = DatadogQueryEvaluator().evaluate(
        problem, problem.solution or ""
    )

    assert (passed, score) == (False, 0.0)
    assert error == "Reference query result did not match declared expected result"
    assert details["reference_result"]


def test_evaluator_accepts_declared_empty_result():
    empty_query = "SELECT architecture FROM aws.ec2_instance WHERE 1 = 0"
    problem = replace(
        _problem("Public DDSQL - Running EC2 Instances by Architecture"),
        solution=empty_query,
        expected_result=[],
    )

    assert DatadogQueryEvaluator().evaluate(problem, empty_query)[:3] == (
        True,
        "",
        1.0,
    )


def test_datadog_corpus_has_at_most_two_empty_expected_results():
    problems = [
        problem
        for problem in ProblemLoader(str(PROBLEMS_DIR)).load_all_problems()
        if problem.type == "datadog_query"
    ]

    empty = [problem.name for problem in problems if not problem.expected_result]

    assert len(empty) <= 2, empty


def test_relative_time_windows_keep_their_length_across_dst_fold(monkeypatch):
    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    try:
        world = DatadogWorld({"tables": {}})
        start, end = world.connection.execute(
            "SELECT (TIMESTAMPTZ '2026-11-01 06:33:00+00' - INTERVAL '1 hour')::TIMESTAMP, "
            "(TIMESTAMPTZ '2026-11-01 06:33:00+00')::TIMESTAMP"
        ).fetchone()
        world.close()
    finally:
        monkeypatch.delenv("TZ")
        time.tzset()

    assert end - start == timedelta(hours=1)


def test_results_equal_tolerates_floating_point_ulp_drift_only():
    assert _results_equal(
        [{"service": "api-gateway", "p95_duration_ns": 224350000.0}],
        [{"service": "api-gateway", "p95_duration_ns": 224349999.999}],
        order_matters=False,
    )
    assert not _results_equal(
        [{"service": "api-gateway", "p95_duration_ns": 224350001.0}],
        [{"service": "api-gateway", "p95_duration_ns": 224350000.0}],
        order_matters=False,
    )
    assert not _results_equal(
        [{"value": 0.001}],
        [{"value": 0.0}],
        order_matters=True,
    )
    assert not _results_equal(
        [{"flag": True}],
        [{"flag": 1}],
        order_matters=True,
    )
