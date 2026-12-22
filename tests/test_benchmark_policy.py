import json
import threading

import pytest

from src.benchmark_policy import (
    ALLOWED_BENCHMARK_MODELS,
    ALLOWED_JUDGE_MODELS,
    EXPERIMENTAL_OPENAI_TOOL_VARIANTS,
    MAX_FRESH_RUNS_PER_MODEL,
    DEFAULT_BENCHMARK_MODEL,
    DEFAULT_JUDGE_MODEL,
    BenchmarkPolicyError,
    BenchmarkRunLimitError,
    build_run_metadata,
    fresh_run_count,
    validate_allowed_model,
)
from src.benchmark_version import (
    BENCHMARK_VERSION_METADATA_KEY,
    CURRENT_BENCHMARK_VERSION,
)
from src.benchmark_suite import SUITES
from src.database import BenchmarkDatabase
from src.problem_loader import Problem
from src.runner import BenchmarkRunner


def _policy_runner(tmp_path):
    problem = Problem(
        name="Policy Test",
        description="",
        type="qa",
        category="tests",
        problem_text="Return ok.",
    )

    class FakeClient:
        def __init__(self):
            self.validate_calls = 0

        def validate_model(self):
            self.validate_calls += 1

    class FakeLoader:
        problems_dir = "problems"

        def load_all_problems(self):
            return [problem]

    runner = BenchmarkRunner.__new__(BenchmarkRunner)
    runner.model = "openai/gpt-5.6-sol:low"
    runner.temperature = 0
    runner.max_tokens = 128
    runner.max_workers = 1
    runner.problem_timeout = 1
    runner.problem_retries = 0
    runner.retry_delay = 0
    runner.request_delay = 0
    runner.judge_model = "openai/gpt-5.6-sol:low"
    runner.reasoning_effort = "low"
    runner.enforce_execution_policy = True
    runner.client = FakeClient()
    runner.loader = FakeLoader()
    runner.db = BenchmarkDatabase(str(tmp_path / "benchmark.db"))
    runner.db_lock = threading.Lock()
    runner._run_problem = lambda problem, verbose=False: {
        "problem_name": problem.name,
        "problem_type": problem.type,
        "category": problem.category,
        "prompt": problem.problem_text,
        "response": "ok",
        "expected": "ok",
        "passed": True,
        "score": 1.0,
        "weight": 1.0,
        "error_message": None,
        "execution_time": 0.0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "cost": 0.0,
        "metadata": None,
    }
    return runner


def test_decisions_metadata_uses_its_own_corpus_revision():
    metadata = json.loads(build_run_metadata(
        None, {"benchmark_suite": "decisions_v1"}, consume_fresh_run=True,
    ))
    assert metadata["benchmark_version"] == SUITES["decisions_v1"]["corpus_revision"]


def test_fresh_budget_is_shared_across_suites(tmp_path):
    runner = _policy_runner(tmp_path)
    old_metadata = build_run_metadata(
        None, {"benchmark_suite": "v1"},
        consume_fresh_run=True, fresh_run_count_floor=2,
    )
    old_id = runner.db.create_run(runner.model, old_metadata)
    runner.suite = "decisions_v1"
    new_id = runner.run_benchmark(continue_run=True)
    assert new_id != old_id
    assert fresh_run_count(runner.db.get_run(new_id)["metadata"]) == 4
    assert runner.db.get_run(old_id)["metadata"] == old_metadata


def test_default_models_use_xai_grok_4_7_and_luna():
    assert DEFAULT_BENCHMARK_MODEL == "xai/grok-4.7:high"
    assert DEFAULT_JUDGE_MODEL == "openai/gpt-6-luna:low"


def test_exhausted_v1_budget_blocks_a_fresh_decisions_run(tmp_path):
    runner = _policy_runner(tmp_path)
    old_metadata = json.dumps({"benchmark_policy": {"fresh_runs": 10}})
    runner.db.create_run(runner.model, old_metadata)
    runner.suite = "decisions_v1"
    with pytest.raises(BenchmarkRunLimitError, match="10/10"):
        runner.run_benchmark(continue_run=True)
    assert runner.client.validate_calls == 0


def test_only_public_calibration_models_are_allowed():
    assert "xai/grok-4.7:high" in ALLOWED_BENCHMARK_MODELS
    assert "xai/grok-4.7" in ALLOWED_BENCHMARK_MODELS
    assert "openai/gpt-6.2-astra:high" in ALLOWED_BENCHMARK_MODELS
    assert "anthropic/opus-5.5:high" in ALLOWED_BENCHMARK_MODELS
    assert "google/gemini-4-neon:high" in ALLOWED_BENCHMARK_MODELS
    for model in ALLOWED_BENCHMARK_MODELS:
        assert "-alpha" not in model
        assert "-eap" not in model
        assert not model.startswith("grok/")
        assert validate_allowed_model(model) == model

    with pytest.raises(BenchmarkPolicyError, match="not allowed"):
        validate_allowed_model("google/gemini-3.5-flash")

    assert not ALLOWED_BENCHMARK_MODELS & EXPERIMENTAL_OPENAI_TOOL_VARIANTS


def test_only_explicit_models_are_allowed_as_judges():
    assert "openai/gpt-6-luna:low" in ALLOWED_JUDGE_MODELS
    assert "xai/grok-4.7:low" in ALLOWED_JUDGE_MODELS
    for model in ALLOWED_JUDGE_MODELS:
        assert "-alpha" not in model
        assert "-eap" not in model
    with pytest.raises(BenchmarkPolicyError, match="not allowed"):
        validate_allowed_model("openai/gpt-oss-20b:free", role="judge")


@pytest.mark.parametrize(
    "model",
    [
        "google/gemini-3.5-flash",
        "openai/unknown-model",
        "xai/unknown-grok",
    ],
)
def test_runner_constructor_rejects_disallowed_model_before_client_setup(model):
    with pytest.raises(BenchmarkPolicyError, match="not allowed"):
        BenchmarkRunner(model=model)


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
@pytest.mark.parametrize("model_name", ["gpt-5.6-sol", "gpt-6.2-astra"])
def test_openai_runner_forces_variant_reasoning(
    monkeypatch, tmp_path, effort, model_name
):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"openai/{model_name}:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="none",
    )
    try:
        assert runner.reasoning_effort == effort
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_gpt_54_mini_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"openai/gpt-5.4-mini:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="xhigh",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize(
    "model_base", ["codex/gpt-5.4", "codex/gpt-5.4-mini", "codex/gpt-5.5"]
)
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_codex_gpt_54_runner_forces_variant_reasoning(
    monkeypatch, tmp_path, model_base, effort
):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "codex_responses"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"{model_base}:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="xhigh",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high"])
def test_gpt_5_mini_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"openai/gpt-5-mini:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="xhigh",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh"])
def test_gpt_54_nano_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"openai/gpt-5.4-nano:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="xhigh",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_nova_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"openai/gpt-5.6-terra:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="none",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
        assert client_settings["timeout"] is None
        assert client_settings["max_retries"] == 1
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_opal_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"openai/gpt-5.6-luna:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="none",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
        assert client_settings["timeout"] is None
        assert client_settings["max_retries"] == 1
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_anthropic_runner_forces_effort_and_temperature_one(
    monkeypatch, tmp_path, effort
):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "anthropic"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)
    runner = BenchmarkRunner(
        model=f"anthropic/sonnet-5:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        temperature=0,
        reasoning_effort="none",
        anthropic_task_budget=112_000,
    )
    try:
        assert runner.temperature == 1.0
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
        assert client_settings["anthropic_task_budget"] == 112_000
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high", "xhigh", "max"])
def test_xai_grok_45_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "xai_responses"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"xai/grok-4.5:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="high",
    )
    try:
        assert runner.reasoning_effort == effort
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("model_base", ["xai/grok-4.7", "xai/grok-4.6"])
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_xai_grok_46_47_runner_forces_variant_reasoning(
    monkeypatch, tmp_path, model_base, effort
):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "xai_responses"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"{model_base}:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="high",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["minimal", "low", "medium", "high", "xhigh"])
def test_muse_runner_forces_variant_reasoning(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "meta_responses"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"meta/muse-spark-1.1:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="high",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 128_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_muse_13_runner_uses_32k_cap(monkeypatch, tmp_path, effort):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "meta_responses"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model=f"meta/muse-spark-1.3:{effort}",
        db_path=str(tmp_path / "benchmark.db"),
        reasoning_effort="low",
    )
    try:
        assert runner.reasoning_effort == effort
        assert runner.max_tokens == 32_000
        assert client_settings["reasoning_effort"] == effort
    finally:
        runner.db.close()


def test_xai_runner_does_not_use_coding_prefill(monkeypatch, tmp_path):
    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "xai_responses"

        def __init__(self, **_kwargs):
            pass

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model="xai/grok-4.7:high",
        db_path=str(tmp_path / "benchmark.db"),
    )
    try:
        problem = Problem(
            name="Code",
            description="",
            type="coding",
            category="tests",
            problem_text="Write code.",
        )
        assert runner._assistant_prefill_for_problem(problem) is None
    finally:
        runner.db.close()


def test_cerebras_runner_clamps_workers_to_one(monkeypatch, tmp_path):
    client_settings = {}

    class FakeClient:
        code_interpreter = False
        programmatic_tool_calling = False
        provider = "cerebras"

        def __init__(self, **kwargs):
            client_settings.update(kwargs)

    monkeypatch.setattr("src.runner.OpenRouterClient", FakeClient)

    runner = BenchmarkRunner(
        model="cerebras/gemma-4-31b",
        judge_model="google/gemini-3.1-pro-preview",
        db_path=str(tmp_path / "benchmark.db"),
        max_workers=8,
    )
    try:
        assert runner.max_workers == 1
        assert client_settings["max_retries"] == 1
    finally:
        runner.db.close()


def test_runner_rejects_more_than_sixty_four_workers(tmp_path):
    runner = _policy_runner(tmp_path)
    runner.max_workers = 65
    try:
        with pytest.raises(ValueError, match="max_workers must be between 1 and 64"):
            runner.run_benchmark(verbose=False)
    finally:
        runner.close()


def test_runner_rejects_negative_request_delay(tmp_path):
    runner = _policy_runner(tmp_path)
    runner.request_delay = -1
    try:
        with pytest.raises(ValueError, match="request_delay must be non-negative"):
            runner.run_benchmark(verbose=False)
    finally:
        runner.close()


def test_experimental_code_interpreter_variant_persists_metadata(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.runner.validate_allowed_model", lambda model, role="benchmark": model
    )
    runner = _policy_runner(tmp_path)
    runner.model = "openai/gpt-5.6-sol:code"
    runner.code_interpreter = True
    try:
        run_id = runner.run_benchmark(verbose=False)
        run = runner.db.get_run(run_id)
        metadata = json.loads(run["metadata"])

        assert run["model_name"] == "openai/gpt-5.6-sol:code"
        assert metadata["code_interpreter"] is True
    finally:
        runner.close()


def test_experimental_code_ptc_variant_persists_metadata(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "src.runner.validate_allowed_model", lambda model, role="benchmark": model
    )
    runner = _policy_runner(tmp_path)
    runner.model = "openai/gpt-5.6-sol:code-ptc"
    runner.code_interpreter = True
    runner.programmatic_tool_calling = True
    try:
        run_id = runner.run_benchmark(verbose=False)
        run = runner.db.get_run(run_id)
        metadata = json.loads(run["metadata"])

        assert run["model_name"] == "openai/gpt-5.6-sol:code-ptc"
        assert metadata["code_interpreter"] is True
        assert metadata["programmatic_tool_calling"] is True
    finally:
        runner.close()


def test_anthropic_task_budget_persists_metadata(tmp_path):
    runner = _policy_runner(tmp_path)
    runner.model = "anthropic/sonnet-5:max"
    runner.reasoning_effort = "max"
    runner.anthropic_task_budget = 112_000
    try:
        run_id = runner.run_benchmark(verbose=False)
        metadata = json.loads(runner.db.get_run(run_id)["metadata"])

        assert metadata["anthropic_task_budget"] == 112_000
    finally:
        runner.close()


def test_runner_paces_problem_starts(monkeypatch, tmp_path):
    runner = _policy_runner(tmp_path)
    runner.request_delay = 4
    runner._request_slot_lock = threading.Lock()
    runner._last_request_started_at = 10
    monotonic_values = iter([11, 15])
    sleeps = []
    monkeypatch.setattr("src.runner.time.monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr("src.runner.time.sleep", sleeps.append)
    try:
        runner._wait_for_request_slot()
        assert sleeps == [3]
        assert runner._last_request_started_at == 15
    finally:
        runner.close()


def test_fresh_runs_consume_persisted_budget_and_continue_does_not(tmp_path):
    runner = _policy_runner(tmp_path)
    reservations = []

    def record_reservation(run_id):
        reservations.append(
            (
                run_id,
                fresh_run_count(runner.db.get_run(run_id)["metadata"]),
                len(runner.db.get_active_result_map(run_id)),
            )
        )

    try:
        for _ in range(MAX_FRESH_RUNS_PER_MODEL):
            run_id = runner.run_benchmark(
                verbose=False,
                on_fresh_run_reserved=record_reservation,
            )

        run = runner.db.get_run(run_id)
        assert fresh_run_count(run["metadata"]) == MAX_FRESH_RUNS_PER_MODEL
        assert json.loads(run["metadata"])["judge_model"] == "openai/gpt-5.6-sol:low"
        assert json.loads(run["metadata"])["reasoning_effort"] == "low"
        assert (
            json.loads(run["metadata"])[BENCHMARK_VERSION_METADATA_KEY]
            == CURRENT_BENCHMARK_VERSION
        )
        assert reservations == [
            (run_id, fresh_run, 0)
            for fresh_run in range(1, MAX_FRESH_RUNS_PER_MODEL + 1)
        ]

        conn = runner.db._get_connection()
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM results WHERE run_id = ?", (run_id,)
            ).fetchone()[0]
            == MAX_FRESH_RUNS_PER_MODEL
        )
        assert (
            conn.execute(
                """
                SELECT COUNT(*)
                FROM results
                WHERE run_id = ?
                  AND invalidated_at IS NULL
                """,
                (run_id,),
            ).fetchone()[0]
            == 1
        )

        continued_run_id = runner.run_benchmark(
            continue_run=True,
            verbose=False,
            on_fresh_run_reserved=record_reservation,
        )
        assert continued_run_id == run_id
        assert fresh_run_count(runner.db.get_run(run_id)["metadata"]) == 10
        assert len(reservations) == MAX_FRESH_RUNS_PER_MODEL

        with pytest.raises(BenchmarkRunLimitError, match="10/10"):
            runner.run_benchmark(verbose=False)
    finally:
        runner.close()
