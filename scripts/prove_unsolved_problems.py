#!/usr/bin/env -S uv run python
"""Recompute and prove ground truth for benchmark problems no model solved."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Callable

from scripts.generate_expert_challenges import (
    CHALLENGES,
    ROOT,
    render_challenge,
)
from scripts.generate_staff_reconciliation_problems import (
    generated_files as generated_reconciliation_files,
    incident_result,
)
from scripts.generate_staff_stateful_problems import (
    autoscaling_result,
    breaker_result,
    cache_result,
    generated_files as generated_stateful_files,
    geo_result,
    migration_result,
    quota_result,
    raft_result,
    saga_result,
)
from src.problem_loader import ProblemLoader


EXPERT_NAMES = {
    *(f"Expert XL Automaton Counting {label}" for label in "AB"),
    *(f"Expert XL Toroidal Cellular Automaton {label}" for label in "AB"),
}

STAFF_SOLVERS: dict[str, Callable[[list[tuple[str, ...]]], str]] = {
    "Staff XXL Cache Dependency Reconciliation": cache_result,
    "Staff XXL Circuit Breaker Reconciliation": breaker_result,
    "Staff XXL Geo Replication Reconciliation": geo_result,
    "Staff XXL Hierarchical Quota Reconciliation": quota_result,
    "Staff XXL Incident Lifecycle Reconciliation": incident_result,
    "Staff XXL Online Migration State Reconciliation": migration_result,
    "Staff XXL Replicated Log Reconciliation": raft_result,
    "Staff XXL Saga Compensation Reconciliation": saga_result,
    "Staff XXL Zonal Autoscaling Reconciliation": autoscaling_result,
}

TARGET_NAMES = EXPERT_NAMES | STAFF_SOLVERS.keys()
EVENT_RE = re.compile(r"(?P<name>[a-z]+)\((?P<arguments>.*)\)")


@dataclass(frozen=True)
class Proof:
    problem: str
    case: str
    method: str
    answer: str
    input_sha256: str
    proof_sha256: str


def _independent_automaton_count(case: dict) -> str:
    """Count through a prefix-state DFA rather than generator tail recursion."""
    length = int(case["length"])
    max_run = int(case["max_run"])
    prefix = str(case["prefix"])
    suffix = str(case["suffix"])
    target_ones = int(case["ones"])
    forbidden = tuple(map(str, case["forbidden"])) + (
        "0" * (max_run + 1),
        "1" * (max_run + 1),
    )

    forced: dict[int, str] = {}
    for index, bit in enumerate(prefix):
        forced[index] = bit
    for index, bit in enumerate(suffix, start=length - len(suffix)):
        if index in forced and forced[index] != bit:
            return "0"
        forced[index] = bit

    proper_prefixes = {""}
    for pattern in forbidden:
        proper_prefixes.update(pattern[:size] for size in range(1, len(pattern)))

    def transition(state: str, bit: str) -> str | None:
        candidate = state + bit
        if any(candidate.endswith(pattern) for pattern in forbidden):
            return None
        return max(
            (prefix for prefix in proper_prefixes if candidate.endswith(prefix)),
            key=len,
        )

    counts = {("", 0): 1}
    for position in range(length):
        next_counts: dict[tuple[str, int], int] = defaultdict(int)
        for (state, ones), count in counts.items():
            for bit in forced.get(position, "01"):
                next_ones = ones + (bit == "1")
                if next_ones > target_ones:
                    continue
                next_state = transition(state, bit)
                if next_state is not None:
                    next_counts[(next_state, next_ones)] += count
        counts = next_counts

    return str(
        sum(
            count
            for (_state, ones), count in counts.items()
            if ones == target_ones
        )
    )


def _independent_toroidal_life(case: dict) -> str:
    """Simulate Life with a live-coordinate set instead of a boolean matrix."""
    rows = list(map(str, case["rows"]))
    height = len(rows)
    width = len(rows[0])
    live = {
        (row, column)
        for row, values in enumerate(rows)
        for column, value in enumerate(values)
        if value == "1"
    }

    for _ in range(int(case["rounds"])):
        neighbor_counts: dict[tuple[int, int], int] = defaultdict(int)
        for row, column in live:
            for row_delta in (-1, 0, 1):
                for column_delta in (-1, 0, 1):
                    if row_delta == column_delta == 0:
                        continue
                    neighbor = (
                        (row + row_delta) % height,
                        (column + column_delta) % width,
                    )
                    neighbor_counts[neighbor] += 1
        live = {
            cell
            for cell, neighbors in neighbor_counts.items()
            if neighbors == 3 or (neighbors == 2 and cell in live)
        }

    rendered = [
        "".join("1" if (row, column) in live else "0" for column in range(width))
        for row in range(height)
    ]
    return "/".join(rendered) + f"|live={len(live)}"


def _parse_events(case_input: str) -> list[tuple[str, ...]]:
    events = []
    for line in case_input.splitlines():
        if not line or line.startswith("Start:"):
            continue
        match = EVENT_RE.fullmatch(line)
        if match is None:
            raise AssertionError(f"Unparseable event: {line}")
        arguments = match.group("arguments")
        events.append(
            (
                match.group("name"),
                *(arguments.split(",") if arguments else ()),
            )
        )
    return events


def _field(answer: str, name: str) -> int:
    match = re.search(rf"(?:^|;){re.escape(name)}=(\d+)(?:;|$)", answer)
    if match is None:
        raise AssertionError(f"Missing {name} in {answer}")
    return int(match.group(1))


def _check_counter_invariant(problem: str, events: list[tuple[str, ...]], answer: str):
    if problem == "Staff XXL Incident Lifecycle Reconciliation":
        accepted = _field(answer, "accepted")
        id_operations = sum(event[0] != "epoch" for event in events)
        if accepted > id_operations:
            raise AssertionError(f"{problem}: accepted exceeds ID operations")
        return

    accepted = _field(answer, "accepted")
    rejected = _field(answer, "rejected")
    ignored = (
        sum(event[0] == "tick" for event in events)
        if problem
        in {
            "Staff XXL Circuit Breaker Reconciliation",
            "Staff XXL Hierarchical Quota Reconciliation",
            "Staff XXL Zonal Autoscaling Reconciliation",
        }
        else 0
    )
    if accepted + rejected + ignored != len(events):
        raise AssertionError(
            f"{problem}: {accepted=} + {rejected=} + {ignored=} != {len(events)}"
        )


def _proof(
    problem: str,
    case_name: str,
    method: str,
    case_input: str,
    expected: str,
    actual: str,
) -> Proof:
    if actual != expected:
        raise AssertionError(
            f"{problem} {case_name}: expected {expected!r}, recomputed {actual!r}"
        )
    input_sha = hashlib.sha256(case_input.encode()).hexdigest()
    proof_sha = hashlib.sha256(
        f"{problem}\0{case_name}\0{method}\0{input_sha}\0{actual}".encode()
    ).hexdigest()
    return Proof(problem, case_name, method, actual, input_sha, proof_sha)


def prove_all() -> list[Proof]:
    loader = ProblemLoader(str(ROOT / "problems"))
    proofs = []

    challenges = {
        challenge.name: challenge
        for challenge in CHALLENGES
        if challenge.name in EXPERT_NAMES
    }
    if challenges.keys() != EXPERT_NAMES:
        raise AssertionError("Expert proof target set drifted")

    for name in sorted(challenges):
        challenge = challenges[name]
        path = ROOT / "problems" / challenge.path
        if path.read_text(encoding="utf-8") != render_challenge(challenge):
            raise AssertionError(f"Generated expert problem drift: {path}")
        problem = loader.load_problem(path)
        solver = (
            _independent_automaton_count
            if "Automaton Counting" in name
            else _independent_toroidal_life
        )
        method = (
            "independent-prefix-dfa-dp"
            if "Automaton Counting" in name
            else "independent-live-set-simulation"
        )
        for test_case in problem.test_cases or []:
            case_input = str(test_case.input)
            actual = solver(json.loads(case_input))
            proofs.append(
                _proof(
                    name,
                    test_case.name,
                    method,
                    case_input,
                    str(test_case.expected_output),
                    actual,
                )
            )

    generated_staff = {
        **generated_stateful_files(),
        **generated_reconciliation_files(),
    }
    staff_paths = {}
    for path, content in generated_staff.items():
        if path.read_text(encoding="utf-8") != content:
            raise AssertionError(f"Generated staff problem drift: {path}")
        problem = loader.load_problem(path)
        if problem.name in STAFF_SOLVERS:
            staff_paths[problem.name] = path
    if staff_paths.keys() != STAFF_SOLVERS.keys():
        raise AssertionError("Staff proof target set drifted")

    for name in sorted(staff_paths):
        problem = loader.load_problem(staff_paths[name])
        solver = STAFF_SOLVERS[name]
        for test_case in problem.test_cases or []:
            case_input = str(test_case.input)
            events = _parse_events(case_input)
            actual = solver(events)
            _check_counter_invariant(name, events, actual)
            proofs.append(
                _proof(
                    name,
                    test_case.name,
                    f"event-replay:{solver.__name__}",
                    case_input,
                    str(test_case.expected_output),
                    actual,
                )
            )

    if len(proofs) != 39:
        raise AssertionError(f"Expected 39 proofs, got {len(proofs)}")
    return proofs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit machine-readable proof")
    args = parser.parse_args()
    proofs = prove_all()
    if args.json:
        print(json.dumps([asdict(proof) for proof in proofs], indent=2))
    else:
        for proof in proofs:
            print(
                f"PASS {proof.problem} {proof.case}: {proof.method} "
                f"answer_sha256={hashlib.sha256(proof.answer.encode()).hexdigest()}"
            )
        print(f"Proved {len(proofs)} cases across {len(TARGET_NAMES)} problems.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
