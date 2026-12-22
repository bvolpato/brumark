import re
import sqlite3
from pathlib import Path

import pytest

from scripts.generate_staff_hard_problems import generated_files as generated_hard_files
from scripts.generate_staff_expert_problems import (
    generated_files as generated_expert_files,
)
from scripts.generate_staff_reconciliation_problems import (
    generated_files as generated_reconciliation_files,
)
from scripts.generate_staff_stateful_problems import (
    cache_result,
    generated_files as generated_stateful_files,
)
from scripts.generate_staff_xl_problems import generated_files as generated_xl_files
from src.evaluators.qa_evaluator import QAEvaluator
from src.problem_loader import ProblemLoader

PROBLEM_PATHS = [
    Path("problems/query_plans/postgres_plan_interpretation.md"),
    Path("problems/query_plans/trino_plan_interpretation.md"),
    Path("problems/engineering_analysis/benchmark_run_analysis.md"),
    Path("problems/engineering_analysis/config_composition.md"),
    Path("problems/engineering_analysis/dataset_quality_audit.md"),
    Path("problems/engineering_analysis/incident_evidence_triage.md"),
    Path("problems/engineering_analysis/migration_safety.md"),
    Path("problems/engineering_analysis/operational_tables.md"),
    Path("problems/engineering_analysis/capacity_cost_planning_advanced.md"),
    Path("problems/engineering_analysis/ci_build_release_advanced.md"),
    Path("problems/engineering_analysis/database_transactions_advanced.md"),
    Path("problems/engineering_analysis/distributed_systems_invariants_advanced.md"),
    Path("problems/engineering_analysis/experiment_design_advanced.md"),
    Path("problems/engineering_analysis/incident_diagnosis_advanced.md"),
    Path("problems/engineering_analysis/migration_rollout_advanced.md"),
    Path("problems/engineering_analysis/build_scheduler_xl.md"),
    Path("problems/engineering_analysis/build_scheduler_xxl.md"),
    Path("problems/engineering_analysis/register_linearizability_hard.md"),
    Path("problems/engineering_analysis/incident_cohorts_hard.md"),
    Path("problems/engineering_analysis/lease_fencing_hard.md"),
    Path("problems/engineering_analysis/failure_domain_capacity_hard.md"),
    Path("problems/engineering_analysis/build_cache_provenance_hard.md"),
    Path("problems/engineering_analysis/event_time_windows_xl.md"),
    Path("problems/engineering_analysis/mvcc_replay_xl.md"),
    Path("problems/engineering_analysis/ci_dag_resolution_xl.md"),
    Path("problems/engineering_analysis/sampled_cohort_reconciliation_xl.md"),
    Path("problems/engineering_analysis/event_time_windows_xxl.md"),
    Path("problems/engineering_analysis/mvcc_replay_xxl.md"),
    Path("problems/engineering_analysis/ci_dag_resolution_xxl.md"),
    Path("problems/engineering_analysis/sampled_cohort_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/migration_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/lease_quorum_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/build_cache_provenance_xxl.md"),
    Path("problems/engineering_analysis/queue_redelivery_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/inventory_reservations_xxl.md"),
    Path("problems/engineering_analysis/cdc_undo_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/deployment_rollout_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/incident_lifecycle_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/two_phase_commit_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/raft_log_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/geo_replication_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/hierarchical_quota_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/online_migration_state_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/circuit_breaker_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/zonal_autoscaling_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/cache_dependency_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/saga_compensation_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/event_replay_xl.md"),
    Path("problems/engineering_analysis/event_reconciliation_xxl.md"),
    Path("problems/engineering_analysis/migration_replay_xl.md"),
    Path("problems/engineering_analysis/operational_tables_xl.md"),
    Path("problems/code_review/api_compatibility_review.md"),
    Path("problems/code_review/concurrency_lifecycle_review.md"),
    Path("problems/code_review/api_evolution_advanced.md"),
    Path("problems/code_review/concurrency_failure_modes_advanced.md"),
    Path("problems/code_review/patch_risk_prioritization_advanced.md"),
    Path("problems/code_review/sql_semantics_advanced.md"),
    Path("problems/code_review/sql_execution_xl.md"),
    Path("problems/code_review/patch_failure_review_hard.md"),
    Path("problems/query_plans/distributed_plan_accounting_xl.md"),
    Path("problems/query_plans/query_plan_costing_advanced.md"),
    Path("problems/query_plans/sql_result_semantics_hard.md"),
    Path("problems/query_plans/plan_accounting_hard.md"),
    Path("problems/query_plans/plan_tree_accounting_xl.md"),
    Path("problems/query_plans/sql_execution_semantics_xl.md"),
    Path("problems/query_plans/plan_tree_accounting_xxl.md"),
    Path("problems/query_plans/sql_execution_semantics_xxl.md"),
    Path("problems/reporting/benchmark_delta_table.md"),
    Path("problems/reporting/operational_decision_table_advanced.md"),
    Path("problems/reporting/rollout_status_table.md"),
]

FORBIDDEN_INTERNAL_MARKERS = {
    "datadog",
    "slack.com",
}


def _load_staff_problems():
    loader = ProblemLoader()
    return [loader.load_problem(path) for path in PROBLEM_PATHS]


def _independently_replay_fenced_ledger(case_input: str) -> str:
    lines = case_input.splitlines()
    start = re.fullmatch(r"Start: epoch=(\d+); A=(\d+); B=(\d+); C=(\d+)", lines[0])
    assert start is not None
    epoch = int(start.group(1))
    balances = dict(zip("ABC", map(int, start.groups()[1:])))
    accepted: dict[str, dict[str, int]] = {}
    reversed_targets: set[str] = set()

    for line in lines[1:]:
        operation = re.fullmatch(r"(promote|credit|transfer|reverse)\((.*)\)", line)
        assert operation is not None
        kind, raw_arguments = operation.groups()
        arguments = raw_arguments.split(",")
        if kind == "promote":
            epoch = max(epoch, int(arguments[0]))
            continue

        operation_epoch = int(arguments[0])
        operation_id = arguments[1]
        if operation_epoch != epoch or operation_id in accepted:
            continue

        if kind == "credit":
            deltas = {arguments[2]: int(arguments[3])}
        elif kind == "transfer":
            source, target, amount = arguments[2], arguments[3], int(arguments[4])
            if balances[source] < amount:
                continue
            deltas = {source: -amount, target: amount}
        else:
            target_id = arguments[2]
            if target_id not in accepted or target_id in reversed_targets:
                continue
            deltas = {account: -delta for account, delta in accepted[target_id].items()}
            reversed_targets.add(target_id)

        for account, delta in deltas.items():
            balances[account] += delta
        accepted[operation_id] = deltas

    return (
        f"A={balances['A']};B={balances['B']};C={balances['C']};"
        f"epoch={epoch};applied={len(accepted)};reversed={len(reversed_targets)}"
    )


def test_staff_engineering_problem_set_is_weighted_and_synthetic():
    problems = _load_staff_problems()

    assert len(problems) == 70
    assert sum(len(problem.test_cases or []) for problem in problems) == 484
    assert (
        sum(problem.metadata.get("scoring") == "markdown_table" for problem in problems)
        == 3
    )
    assert all(problem.metadata.get("synthetic") is True for problem in problems)
    assert all(problem.weight >= 5 for problem in problems)
    assert sum(problem.weight for problem in problems) == 2890


def test_open_ended_code_review_diagnoses_use_judge_fallback():
    loader = ProblemLoader()

    for path in (
        Path("problems/code_review/api_compatibility_review.md"),
        Path("problems/code_review/concurrency_lifecycle_review.md"),
    ):
        problem = loader.load_problem(path)
        assert problem.metadata["use_judge"] is True
        assert problem.metadata["judge_weight"] == 1.0


def test_canonical_corpus_uses_bugfixes_instead_of_coding_exercises():
    problems = ProblemLoader().load_all_problems()

    assert not [problem for problem in problems if problem.type == "coding"]
    assert len([problem for problem in problems if problem.type == "bugfix"]) == 11


def test_generated_staff_xl_problems_are_current():
    assert {
        path: path.read_text(encoding="utf-8") for path in generated_xl_files()
    } == generated_xl_files()


def test_fenced_ledger_prompts_define_counters_and_reversal_semantics():
    loader = ProblemLoader()
    for path in [
        Path("problems/engineering_analysis/event_replay_xl.md"),
        Path("problems/engineering_analysis/event_reconciliation_xxl.md"),
    ]:
        problem = loader.load_problem(path)
        assert problem.metadata["scoring"] == "key_value"
        assert "successful reversal is itself accepted" in problem.problem_text
        assert "`applied` is the total accepted credits, transfers, and reversals" in (
            problem.problem_text
        )
        assert "`reversed` is the number of successful reversal operations" in (
            problem.problem_text
        )


def test_fenced_ledger_xxl_ground_truth_matches_independent_replay():
    problem = ProblemLoader().load_problem(
        Path("problems/engineering_analysis/event_reconciliation_xxl.md")
    )

    assert len(problem.test_cases) == 3
    for test_case in problem.test_cases:
        assert _independently_replay_fenced_ledger(str(test_case.input)) == (
            test_case.expected_output
        )


def test_fenced_ledger_old_applied_interpretation_gets_field_partial_credit():
    problem = ProblemLoader().load_problem(
        Path("problems/engineering_analysis/event_reconciliation_xxl.md")
    )
    response = "\n".join(
        [
            "A=2020;B=1010;C=730;epoch=82;applied=219;reversed=19",
            "A=2175;B=355;C=1500;epoch=60;applied=216;reversed=21",
            "A=225;B=875;C=2685;epoch=85;applied=223;reversed=14",
        ]
    )

    passed, _error, score, details = QAEvaluator().evaluate(problem, response)

    assert passed is False
    assert score == pytest.approx(5 / 6)
    assert details and [detail["score"] for detail in details] == pytest.approx(
        [5 / 6, 5 / 6, 5 / 6]
    )


def test_cache_dependency_evict_does_not_invalidate_dependents():
    """`write` is the only invalidation trigger; `evict` removes one entry.

    A filled entry snapshots its dependency values and versions, so evicting a
    dependency cannot invalidate it. Requiring the dependency to still be
    cached also made invalidation reversible (re-filling the dependency at the
    same version revived the dependent), which contradicts the stated rules.
    """
    evicted_dependency = cache_result(
        [
            ("fill", "i1", "A"),
            ("fill", "i2", "C"),
            ("evict", "i3", "A"),
            ("read", "i4", "C"),
        ]
    )

    assert "hits=1;misses=0" in evicted_dependency
    assert evicted_dependency.startswith("A=-,B=-,C=0/40,")

    written_dependency = cache_result(
        [
            ("fill", "i1", "A"),
            ("fill", "i2", "C"),
            ("write", "i3", "A", 99),
            ("read", "i4", "C"),
        ]
    )

    assert "hits=0;misses=1" in written_dependency
    assert "invalidations=2" in written_dependency


def test_generated_staff_hard_problems_are_current():
    assert {
        path: path.read_text(encoding="utf-8") for path in generated_hard_files()
    } == generated_hard_files()


def test_generated_staff_expert_problems_are_current():
    assert {
        path: path.read_text(encoding="utf-8") for path in generated_expert_files()
    } == generated_expert_files()


def test_generated_staff_reconciliation_problems_are_current():
    assert {
        path: path.read_text(encoding="utf-8")
        for path in generated_reconciliation_files()
    } == generated_reconciliation_files()


def test_generated_staff_stateful_problems_are_current():
    assert {
        path: path.read_text(encoding="utf-8") for path in generated_stateful_files()
    } == generated_stateful_files()


def test_sql_semantics_cases_keep_tables_and_queries_in_model_input():
    problem = ProblemLoader().load_problem(
        Path("problems/query_plans/sql_result_semantics_hard.md")
    )

    assert len(problem.test_cases) == 12
    assert all("Table `" in str(case.input) for case in problem.test_cases)
    assert all("Query:" in str(case.input) for case in problem.test_cases)

    xl_problem = ProblemLoader().load_problem(
        Path("problems/query_plans/sql_execution_semantics_xl.md")
    )
    assert len(xl_problem.test_cases) == 5
    assert all("Table `" in str(case.input) for case in xl_problem.test_cases)
    assert all("Query:" in str(case.input) for case in xl_problem.test_cases)


def test_staff_engineering_problems_do_not_contain_internal_markers():
    corpus = "\n".join(
        path.read_text(encoding="utf-8") for path in PROBLEM_PATHS
    ).casefold()

    assert not {marker for marker in FORBIDDEN_INTERNAL_MARKERS if marker in corpus}


def test_canonical_short_answers_pass_and_every_wrong_answer_loses_credit():
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: None

    for problem in _load_staff_problems():
        if not problem.test_cases:
            continue

        answers = [
            str(test_case.expected_output).splitlines()[0]
            for test_case in problem.test_cases
        ]
        passed, error, score, details = evaluator.evaluate(problem, "\n".join(answers))
        assert passed, f"{problem.name}: {error}"
        assert score == 1.0
        assert details and all(detail["passed"] for detail in details)

        for index in range(len(answers)):
            wrong_answers = answers.copy()
            wrong_answers[index] = "definitely incorrect"
            passed, _, score, details = evaluator.evaluate(
                problem, "\n".join(wrong_answers)
            )
            assert not passed
            assert score < 1.0
            assert details and details[index]["passed"] is False


def test_markdown_table_scoring_accepts_formatting_variations_only():
    problem = ProblemLoader().load_problem(
        Path("problems/reporting/benchmark_delta_table.md")
    )
    evaluator = QAEvaluator()
    response = f"""```markdown
{problem.solution.replace("|---|---:|---:|---:|---:|", "|:---|---:|---:|---:|---:|")}
```"""

    passed, error, score, details = evaluator.evaluate(problem, response)
    assert passed, error
    assert score == 1.0
    assert details is None

    compact_alignment = problem.solution.replace(
        "|---|---:|---:|---:|---:|", "|:--|--:|--:|--:|--:|"
    )
    passed, error, score, _ = evaluator.evaluate(problem, compact_alignment)
    assert passed, error
    assert score == 1.0

    compact_percentage_points = response.replace(" pp", "pp")
    passed, error, score, _ = evaluator.evaluate(problem, compact_percentage_points)
    assert passed, error
    assert score == 1.0

    wrong_value = response.replace("+12.0 pp", "+11.0 pp")
    passed, error, score, _ = evaluator.evaluate(problem, wrong_value)
    assert not passed
    assert error and "Expected Markdown table" in error
    assert 0 < score < 1

    passed, error, score, _ = evaluator.evaluate(
        problem, f"Summary:\n{problem.solution}"
    )
    assert not passed
    assert error == "Response is not a valid standalone Markdown table"
    assert score == 0.0


def test_rollout_table_solution_matches_derived_rules():
    problem = ProblemLoader().load_problem(
        Path("problems/reporting/rollout_status_table.md")
    )
    expected_rows = [
        ["billing", "+0.1 pp", "+25%", "rollback", "revert"],
        ["search", "+1.4 pp", "+5%", "rollback", "revert"],
        ["profile", "+0.1 pp", "+5%", "watch", "monitor"],
        ["catalog", "-0.2 pp", "-5%", "healthy", "continue"],
    ]

    parsed = QAEvaluator._parse_markdown_table(problem.solution)
    assert parsed is not None
    assert parsed[1:] == expected_rows


def test_deployment_rollout_counts_successful_epoch_changes_as_accepted():
    problem = ProblemLoader().load_problem(
        Path("problems/engineering_analysis/deployment_rollout_reconciliation_xxl.md")
    )

    assert [
        str(test_case.expected_output).split(";accepted=")[1].split(";")[0]
        for test_case in problem.test_cases
    ] == ["134", "145", "139"]


def test_advanced_multiple_choice_problems_have_exact_choice_keys():
    multiple_choice = [
        problem
        for problem in _load_staff_problems()
        if problem.metadata.get("answer_format") == "multiple_choice"
    ]

    assert len(multiple_choice) == 10
    for problem in multiple_choice:
        assert len(problem.test_cases) == 14
        assert {
            str(test_case.expected_output).strip() for test_case in problem.test_cases
        } <= {"A", "B", "C", "D"}


def test_advanced_numeric_answers_match_independent_calculations():
    loader = ProblemLoader()
    capacity = loader.load_problem(
        Path("problems/engineering_analysis/capacity_cost_planning_advanced.md")
    )
    query_cost = loader.load_problem(
        Path("problems/query_plans/query_plan_costing_advanced.md")
    )

    assert [
        str(test_case.expected_output).splitlines()[0]
        for test_case in capacity.test_cases
    ] == [
        str(3 * 12),
        "30 minutes",
        f"{4 * 7 / 2.5 * 3:g} TB",
        f"${6 * (40 * 0.80 + 60 * 0.28):.2f}",
        f"{12_000 / (40_000_000 * 0.0005) * 100:g}%",
        "cannot determine",
        f"${(500 * 2) + (1500 * 0.2):g}",
        str(-(-240 // 19)),
        str(32),
        f"{3.6 * 14 / 3 * 2 * 1.2:g} TB",
        "50 minutes",
        f"${8 * (24 * 0.42 + 30 * 0.90 + 46 * 0.24):.2f}",
        f"{(18_000 + 4_000) / (250_000_000 * 0.0001) * 100:g}%",
        str(-(-1024 // 50)),
    ]
    assert [
        str(test_case.expected_output).splitlines()[0]
        for test_case in query_cost.test_cases
    ] == [
        "500x",
        str(3 * 80_000),
        f"{(365 - 7) / 365 * 100:.1f}%",
        f"{20 * 40} MB",
        "no",
        str(12 // 3),
        "11x",
        "90%",
        str(7 * 125_000),
        f"{48 * 75 / 1000:g} GB",
        f"{(730 - 11) / 730 * 100:.2f}%",
        f"{0.42 / (1 / 24):.2f}x",
        str(-(-27 // 4)),
        f"{336 / 360 * 100:.1f}%",
    ]


def test_observed_semantic_variants_are_not_false_negatives():
    loader = ProblemLoader()
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: None
    responses = {
        "benchmark_run_analysis.md": [
            "R1 and R2",
            "Survivorship bias",
            "B is nominally higher; the difference is not statistically significant",
            "Run-to-run variability (e.g., standard deviation)",
            "B",
            "Judge choice is a confounder",
            "Rerun the baseline on v9",
            "Disproportionate category weighting",
        ],
        "dataset_quality_audit.md": [
            "Deduplicate the test set",
            "Incident-level leakage",
            "Environment-grounding validation",
            "Majority-class baseline",
            "Temporal leakage",
            "Normalize before deduplication",
            "Truncation artifact",
            "Label distribution drift",
        ],
        "incident_evidence_triage.md": [
            "The deployment",
            "Connection-pool contention",
            "Insufficient worker capacity",
            "The gateway",
            "Zone-specific capacity imbalance",
            "No conclusion; the query is invalid",
            "Missing failed-path cleanup",
            "The deployment did not initiate the errors",
        ],
        "migration_safety.md": [
            "Idempotency",
            "Idempotency",
            "Expand-and-contract",
            "id > 5000",
            "Lowercased username collisions",
            "Only rows known to use the old default",
            "A fixed high-water mark",
            "Upgrade readers to accept `paused` first",
        ],
        "postgres_plan_interpretation.md": [
            "Composite index on orders(tenant_id, status)",
            "50,000 repeated inner index probes",
            "Sort spilled to disk",
            "Stale statistics; run ANALYZE",
            "Insufficient work_mem made the bitmap lossy",
            "Per-loop timing; about 3 seconds total",
            "Expression index on lower(email)",
            "Hash spilled to disk in 32 batches",
        ],
        "trino_plan_interpretation.md": [
            "Predicate pushdown/partition pruning failed",
            "Predicate pushdown",
            "Partial aggregation",
            "Broadcast regions",
            "Cardinality underestimation",
            "Dynamic filtering",
            "Partial TopN",
            "Blocked time",
        ],
    }

    for filename, answers in responses.items():
        path = next(path for path in PROBLEM_PATHS if path.name == filename)
        problem = loader.load_problem(path)
        passed, error, score, _ = evaluator.evaluate(problem, "\n".join(answers))
        assert passed, f"{problem.name}: {error}"
        assert score == 1.0


def test_mercury_semantic_variants_are_not_false_negatives():
    loader = ProblemLoader()
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: None
    responses = {
        "benchmark_run_analysis.md": [
            "R1 and R2",
            "Survivorship bias from excluding failed requests",
            "No clear winner; 95% CIs overlap",
            "Run-to-run variability (e.g. SD or range)",
            "B",
            "Different judges confound the comparison",
            "Compare both on the same corpus version",
            "Ranking is dominated by an overweighted small category",
        ],
        "concurrency_lifecycle_review.md": [
            "Orphaned tasks",
            "Deadlock",
            "Race condition",
            "Swallowed cancellation",
            "Blocked send",
            "Timer leak",
        ],
        "incident_evidence_triage.md": [
            "Deployment-induced regression",
            "Connection-pool saturation",
            "Worker capacity bottleneck",
            "Gateway layer",
            "AZ-local CPU hotspot",
            "Inconclusive",
            "Missing failure-path cleanup causing a memory leak",
            "Errors predate deployment",
        ],
        "migration_safety.md": [
            "Idempotency",
            "Idempotency",
            "Expand-and-contract",
            "id > 5000",
            "No duplicate lowercased usernames",
            "Only rows known to use the old default (30)",
            "A fixed initial max-id high-water mark",
            "Deploy readers that accept `paused` first",
        ],
        "postgres_plan_interpretation.md": [
            "Index on orders(tenant_id, status)",
            "N+1-style repeated inner index probes",
            "Sort spilled to disk due to insufficient work_mem",
            "Stale statistics; run ANALYZE",
            "Lossy bitmap from insufficient work_mem, causing rechecks",
            "100,000 index probes; multiply per-loop time by loops",
            "Expression index on lower(email)",
            "Hash spill to disk from insufficient work_mem",
        ],
        "trino_plan_interpretation.md": [
            "Predicate pushdown failure",
            "Predicate pushdown",
            "Partial aggregation",
            "Broadcast the regions side",
            "Cardinality underestimation",
            "Dynamic filtering",
            "Partial TopN",
            "Blocked time",
        ],
    }

    for filename, answers in responses.items():
        path = next(path for path in PROBLEM_PATHS if path.name == filename)
        problem = loader.load_problem(path)
        passed, error, score, _ = evaluator.evaluate(problem, "\n".join(answers))
        assert passed, f"{problem.name}: {error}"
        assert score == 1.0

    retry_responses = {
        "benchmark_run_analysis.md": [
            "R1 and R2",
            "Survivorship bias from excluding failures",
            "No clear winner; CIs overlap",
            "Run-to-run standard deviation",
            "B",
            "Judge mismatch confounds the delta",
            "Evaluate both on the same corpus version",
            "An overweighted category dominates the ranking",
        ],
        "incident_evidence_triage.md": [
            "Deployment regression",
            "Connection-pool saturation",
            "Worker capacity saturation",
            "Gateway layer",
            "AZ-specific capacity constraint",
            "The empty result is inconclusive",
            "Failure-path memory leak",
            "Errors predate the deployment",
        ],
        "migration_safety.md": [
            "Idempotent",
            "Idempotency",
            "Expand/contract migration",
            "id > 5000",
            "No duplicate lowercased usernames",
            "Only rows still at the old default (30)",
            "A fixed high-water mark",
            "Deploy compatible readers first",
        ],
        "postgres_plan_interpretation.md": [
            "Composite index on orders (tenant_id, status)",
            "Repeated nested-loop index probes (N+1 pattern)",
            "Sort spilled to disk (work_mem too small)",
            "Stale statistics; ANALYZE",
            "Lossy bitmap from low work_mem",
            "~0.03 ms per loop × 100,000 ≈ 3 s cumulative",
            "Expression index on lower(email)",
            "Hash table spilled to disk in 32 batches (work_mem too small)",
        ],
        "trino_plan_interpretation.md": [
            "No predicate pushdown",
            "Predicate pushdown",
            "Partial aggregation",
            "Broadcast regions",
            "Build-side cardinality underestimation",
            "Dynamic filtering",
            "Partial Top-N",
            "Blocked time",
        ],
    }

    for filename, answers in retry_responses.items():
        path = next(path for path in PROBLEM_PATHS if path.name == filename)
        problem = loader.load_problem(path)
        passed, error, score, _ = evaluator.evaluate(problem, "\n".join(answers))
        assert passed, f"{problem.name}: {error}"
        assert score == 1.0


def test_mercury_partial_variants_keep_incorrect_answers_failed():
    loader = ProblemLoader()
    evaluator = QAEvaluator()
    evaluator._judge_response = lambda *_args, **_kwargs: None
    responses = {
        "api_compatibility_review.md": (
            [
                "Breaking API change",
                "Client failure on unknown enum",
                "Duplicate payment",
                "Cross-tenant data leak",
                "Wire incompatibility",
                "Clock drift",
            ],
            5 / 6,
        ),
        "dataset_quality_audit.md": (
            [
                "Deduplicate the test split",
                "Entity leakage",
                "Schema validation",
                "Majority-class baseline",
                "Temporal leakage",
                "Normalize text before deduplication",
                "Truncated examples",
                "Label shift",
            ],
            7 / 8,
        ),
    }

    for filename, (answers, expected_score) in responses.items():
        path = next(path for path in PROBLEM_PATHS if path.name == filename)
        problem = loader.load_problem(path)
        passed, _, score, _ = evaluator.evaluate(problem, "\n".join(answers))
        assert not passed
        assert score == pytest.approx(expected_score)


def test_advanced_operational_table_solution_is_derived_correctly():
    problem = ProblemLoader().load_problem(
        Path("problems/reporting/operational_decision_table_advanced.md")
    )
    parsed = QAEvaluator._parse_markdown_table(problem.solution)

    assert parsed is not None
    assert parsed[1:] == [
        ["alpha", "+0.3 pp", "+30.0%", "+2.0%", "rollback", "revert"],
        ["beta", "+0.9 pp", "+5.0%", "+1.3%", "rollback", "revert"],
        ["epsilon", "+0.1 pp", "+0.0%", "-20.0%", "rollback", "revert"],
        ["gamma", "+0.1 pp", "+5.0%", "-10.0%", "watch", "monitor"],
        ["zeta", "+0.0 pp", "+5.0%", "+0.0%", "watch", "monitor"],
        ["delta", "-0.2 pp", "-10.0%", "+4.0%", "healthy", "continue"],
    ]


def test_operational_table_scoring_accepts_signed_zero_variants():
    problem = ProblemLoader().load_problem(
        Path("problems/reporting/operational_decision_table_advanced.md")
    )
    response = problem.solution.replace("+0.0%", "0.0%").replace("+0.0 pp", "0 pp")

    passed, error, score, _ = QAEvaluator().evaluate(problem, response)

    assert passed, error
    assert score == 1.0


def test_staff_xl_sql_answers_match_sqlite_execution():
    problem = ProblemLoader().load_problem(
        Path("problems/code_review/sql_execution_xl.md")
    )

    actual = []
    for test_case in problem.test_cases:
        statements = [
            statement.strip()
            for statement in str(test_case.input).split(";")
            if statement.strip()
        ]
        database = sqlite3.connect(":memory:")
        try:
            for statement in statements[:-1]:
                database.execute(statement)
            rows = database.execute(statements[-1]).fetchall()
        finally:
            database.close()
        actual.append(
            "|".join(":".join(str(value) for value in row) for row in rows) or "EMPTY"
        )

    assert actual == [
        str(test_case.expected_output).strip() for test_case in problem.test_cases
    ]
