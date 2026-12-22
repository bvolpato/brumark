from scripts.repair_retryable_results import command_for_snapshot


def test_command_targets_only_explicit_retryable_problems():
    command = command_for_snapshot(
        {
            "model": "openai/gpt-5.4-mini:xhigh",
            "run_id": 33,
            "retryable": 2,
            "problems": ["Missing Response", "Timed Out"],
        },
        results_dir="benchmark_results",
        max_workers=8,
        retries=0,
        retry_delay=15,
        judge_model="openai/gpt-5.6-luna:low",
    )

    assert "--continue" in command
    assert command[command.index("--run-id") + 1] == "33"
    assert command[command.index("--retries") + 1] == "0"
    assert [
        command[index + 1]
        for index, value in enumerate(command)
        if value == "--problem"
    ] == ["Missing Response", "Timed Out"]
