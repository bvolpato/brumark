#!/usr/bin/env -S uv run python
"""Generate large one-shot staff state-reconciliation problems."""

from __future__ import annotations

import argparse
import random
from collections import Counter, deque
from pathlib import Path
from typing import Any


ROOT = Path(__file__).parent.parent
PROBLEMS = ROOT / "problems" / "engineering_analysis"
GENERATED_BY = "scripts/generate_staff_stateful_problems.py"
WEIGHT = 90


def render_problem(
    name: str,
    description: str,
    problem: str,
    cases: list[tuple[str, str]],
    *,
    exact: bool = False,
) -> str:
    rendered = "\n".join(
        f"## case_{index}\n```\n{input_text}\n```\n-->\n{expected}"
        for index, (input_text, expected) in enumerate(cases, 1)
    )
    scoring = "\n  scoring: exact" if exact else ""
    return f"""---
name: {name}
description: {description}
type: qa
weight: {WEIGHT}
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}{scoring}
---

# Problem

{problem.strip()}

Return one output line per test case, in order, with no explanation.

# Test Cases

{rendered}
"""


def checksum_log(entries: list[tuple[int, int]]) -> int:
    return sum(
        index * (term * 31 + value)
        for index, (term, value) in enumerate(entries, start=1)
    ) % 100_003


def raft_result(events: list[tuple[Any, ...]]) -> str:
    nodes = {node: [] for node in "ABCDE"}
    term = 0
    leader = "-"
    commit = 0
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0

    for event in events:
        kind = event[0]
        if kind == "elect":
            _, candidate_term, node = event
            if int(candidate_term) <= term:
                rejected += 1
                continue
            term = int(candidate_term)
            leader = str(node)
            accepted += 1
            continue

        event_term = int(event[1])
        event_id = str(event[2])
        if (
            event_term != term
            or leader == "-"
            or event_id in accepted_ids
            or event_id == "-"
        ):
            rejected += 1
            continue

        valid = False
        if kind == "append":
            value = int(event[3])
            nodes[leader].append((term, value))
            valid = True
        elif kind == "replicate":
            target = str(event[3])
            through = int(event[4])
            if target != leader and 0 <= through <= len(nodes[leader]):
                nodes[target] = list(nodes[leader][:through])
                valid = True
        elif kind == "truncate":
            target = str(event[3])
            through = int(event[4])
            if (
                target != leader
                and commit <= through <= len(nodes[target])
            ):
                nodes[target] = nodes[target][:through]
                valid = True
        elif kind == "commit":
            index = int(event[3])
            if commit < index <= len(nodes[leader]):
                prefix = nodes[leader][:index]
                replicas = sum(nodes[node][:index] == prefix for node in nodes)
                if replicas >= 3:
                    commit = index
                    valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    committed_checksum = checksum_log(nodes[leader][:commit]) if leader != "-" else 0
    node_summary = ",".join(
        f"{node}={len(nodes[node])}/{checksum_log(nodes[node])}" for node in nodes
    )
    return (
        f"term={term};leader={leader};commit={commit};"
        f"committed_checksum={committed_checksum};{node_summary};"
        f"accepted={accepted};rejected={rejected}"
    )


def raft_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    term = 0
    leader = "A"
    next_id = 1
    known_ids: list[str] = []
    estimated_lengths = {node: 0 for node in "ABCDE"}

    for _ in range(420):
        if term == 0 or rng.random() < 0.07:
            candidate_term = term + rng.choice([1, 1, 2, 0, -1])
            leader = rng.choice("ABCDE")
            events.append(("elect", candidate_term, leader))
            if candidate_term > term:
                term = candidate_term
            continue

        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.14
            else f"r{next_id:04d}"
        )
        if event_id == f"r{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        event_term = term + rng.choice([0, 0, 0, 0, -1, 1])
        operation = rng.choices(
            ["append", "replicate", "truncate", "commit"],
            [0.36, 0.34, 0.1, 0.2],
        )[0]
        if operation == "append":
            events.append((operation, event_term, event_id, rng.randint(1, 999)))
            if event_term == term:
                estimated_lengths[leader] += 1
        elif operation == "replicate":
            target = rng.choice("ABCDE")
            through = rng.randint(0, max(1, estimated_lengths[leader] + 2))
            events.append((operation, event_term, event_id, target, through))
            if event_term == term and target != leader:
                estimated_lengths[target] = min(
                    through, estimated_lengths[leader]
                )
        elif operation == "truncate":
            target = rng.choice("ABCDE")
            through = rng.randint(0, max(1, estimated_lengths[target] + 1))
            events.append((operation, event_term, event_id, target, through))
        else:
            index = rng.randint(1, max(1, estimated_lengths[leader] + 1))
            events.append((operation, event_term, event_id, index))

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, raft_result(events)


def geo_result(events: list[tuple[Any, ...]]) -> str:
    regions = "ABC"
    keys = [f"k{index}" for index in range(1, 9)]
    stores: dict[str, dict[str, tuple[int, str, int | None]]] = {
        region: {} for region in regions
    }
    clocks = {region: 0 for region in regions}
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0

    for event in events:
        kind = event[0]
        event_id = str(event[1])
        if event_id in accepted_ids:
            rejected += 1
            continue

        valid = False
        if kind in {"put", "delete"}:
            _, _, region, key, *rest = event
            region = str(region)
            key = str(key)
            if region in regions and key in keys:
                max_seen = max(
                    (
                        version[0]
                        for store in stores.values()
                        if (version := store.get(key)) is not None
                    ),
                    default=0,
                )
                clocks[region] = max(clocks[region], max_seen) + 1
                value = int(rest[0]) if kind == "put" else None
                stores[region][key] = (clocks[region], region, value)
                valid = True
        elif kind == "sync":
            _, _, source, target, key = event
            source = str(source)
            target = str(target)
            key = str(key)
            if (
                source in regions
                and target in regions
                and source != target
                and key in keys
            ):
                incoming = stores[source].get(key)
                current = stores[target].get(key)
                if incoming is not None and (
                    current is None or incoming[:2] > current[:2]
                ):
                    stores[target][key] = incoming
                    clocks[target] = max(clocks[target], incoming[0])
                valid = True
        elif kind == "syncall":
            _, _, source, target = event
            source = str(source)
            target = str(target)
            if source in regions and target in regions and source != target:
                for key, incoming in stores[source].items():
                    current = stores[target].get(key)
                    if current is None or incoming[:2] > current[:2]:
                        stores[target][key] = incoming
                        clocks[target] = max(clocks[target], incoming[0])
                valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    resolved = {}
    divergent = 0
    tombstones = 0
    for key in keys:
        versions = [stores[region].get(key) for region in regions]
        present = [version for version in versions if version is not None]
        winner = max(present, key=lambda version: version[:2]) if present else None
        resolved[key] = winner
        if len(set(versions)) > 1:
            divergent += 1
        if winner is not None and winner[2] is None:
            tombstones += 1

    key_summary = ",".join(
        (
            f"{key}=-"
            if resolved[key] is None
            else f"{key}={resolved[key][0]}{resolved[key][1]}/"
            f"{'X' if resolved[key][2] is None else resolved[key][2]}"
        )
        for key in keys
    )
    return (
        f"{key_summary};clocks=A{clocks['A']},B{clocks['B']},C{clocks['C']};"
        f"divergent={divergent};tombstones={tombstones};"
        f"accepted={accepted};rejected={rejected}"
    )


def geo_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    known_ids: list[str] = []
    next_id = 1
    for _ in range(420):
        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.15
            else f"g{next_id:04d}"
        )
        if event_id == f"g{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        operation = rng.choices(
            ["put", "delete", "sync", "syncall"], [0.42, 0.13, 0.34, 0.11]
        )[0]
        region = rng.choice("ABC")
        key = f"k{rng.randint(1, 8)}"
        if operation == "put":
            events.append((operation, event_id, region, key, rng.randint(1, 999)))
        elif operation == "delete":
            events.append((operation, event_id, region, key))
        elif operation == "sync":
            events.append((operation, event_id, region, rng.choice("ABC"), key))
        else:
            events.append((operation, event_id, region, rng.choice("ABC")))

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, geo_result(events)


PROJECT_TEAM = {
    "A1": "A",
    "A2": "A",
    "B1": "B",
    "B2": "B",
    "C1": "C",
    "C2": "C",
}


def quota_result(events: list[tuple[Any, ...]]) -> str:
    project_limits = {project: 180 for project in PROJECT_TEAM}
    team_limits = {"A": 300, "B": 300, "C": 300}
    org_limit = 780
    epoch = 1
    now = 0
    accepted_ids: set[str] = set()
    reservations: dict[str, dict[str, Any]] = {}
    accepted = 0
    rejected = 0

    def expire() -> None:
        for reservation in reservations.values():
            if reservation["state"] == "active" and reservation["expiry"] < now:
                reservation["state"] = "expired"

    def active_usage(project: str | None = None, team: str | None = None) -> int:
        return sum(
            reservation["amount"]
            for reservation in reservations.values()
            if reservation["state"] == "active"
            and (project is None or reservation["project"] == project)
            and (
                team is None
                or PROJECT_TEAM[reservation["project"]] == team
            )
        )

    for event in events:
        kind = event[0]
        if kind == "tick":
            now = max(now, int(event[1]))
            expire()
            continue
        if kind == "promote":
            new_epoch = int(event[1])
            if new_epoch <= epoch:
                rejected += 1
                continue
            epoch = new_epoch
            for reservation in reservations.values():
                if reservation["state"] == "active":
                    reservation["state"] = "fenced"
            accepted += 1
            continue

        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            rejected += 1
            continue

        valid = False
        if kind == "grant":
            _, _, _, project, amount, expiry = event
            project = str(project)
            amount = int(amount)
            team = PROJECT_TEAM.get(project)
            if (
                team is not None
                and int(expiry) > now
                and active_usage(project=project) + amount <= project_limits[project]
                and active_usage(team=team) + amount <= team_limits[team]
                and active_usage() + amount <= org_limit
            ):
                reservations[event_id] = {
                    "project": project,
                    "amount": amount,
                    "expiry": int(expiry),
                    "state": "active",
                }
                valid = True
        elif kind in {"consume", "release"}:
            target = reservations.get(str(event[3]))
            if target is not None and target["state"] == "active":
                target["state"] = "consumed" if kind == "consume" else "released"
                valid = True
        elif kind == "resize":
            _, _, _, project, new_limit = event
            project = str(project)
            new_limit = int(new_limit)
            if (
                project in project_limits
                and new_limit >= active_usage(project=project)
                and 60 <= new_limit <= 300
            ):
                project_limits[project] = new_limit
                valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    expire()
    states = Counter(
        reservation["state"] for reservation in reservations.values()
    )
    usage = ",".join(
        f"{project}={active_usage(project=project)}/{project_limits[project]}"
        for project in PROJECT_TEAM
    )
    return (
        f"{usage};epoch={epoch};now={now};active={states['active']};"
        f"consumed={states['consumed']};released={states['released']};"
        f"expired={states['expired']};fenced={states['fenced']};"
        f"accepted={accepted};rejected={rejected}"
    )


def quota_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    reservation_ids: list[str] = []
    known_ids: list[str] = []
    next_id = 1
    epoch = 1
    now = 0
    for _ in range(430):
        choice = rng.random()
        if choice < 0.06:
            now += rng.randint(1, 4)
            events.append(("tick", now))
            continue
        if choice < 0.1:
            candidate = epoch + rng.choice([1, 1, 2, 0])
            events.append(("promote", candidate))
            epoch = max(epoch, candidate)
            continue

        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.15
            else f"q{next_id:04d}"
        )
        if event_id == f"q{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, 0, -1, 1])
        operation = rng.choices(
            ["grant", "consume", "release", "resize"],
            [0.45, 0.2, 0.18, 0.17],
        )[0]
        if operation == "grant":
            reservation_ids.append(event_id)
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    rng.choice(list(PROJECT_TEAM)),
                    rng.randrange(10, 91, 10),
                    now + rng.randint(-2, 18),
                )
            )
        elif operation in {"consume", "release"}:
            target = (
                rng.choice(reservation_ids)
                if reservation_ids
                else f"q{rng.randint(1, 9):04d}"
            )
            events.append((operation, event_epoch, event_id, target))
        else:
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    rng.choice(list(PROJECT_TEAM)),
                    rng.randrange(60, 301, 20),
                )
            )

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, quota_result(events)


def migration_result(events: list[tuple[Any, ...]]) -> str:
    rows = {
        row_id: {"version": 0, "value": row_id * 3, "deleted": False}
        for row_id in range(1, 21)
    }
    target = {row_id: dict(row) for row_id, row in rows.items()}
    mode = "dual"
    epoch = 1
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0

    for event in events:
        kind = event[0]
        if kind == "promote":
            new_epoch = int(event[1])
            if new_epoch <= epoch:
                rejected += 1
                continue
            epoch = new_epoch
            mode = "dual"
            accepted += 1
            continue

        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            rejected += 1
            continue

        valid = False
        if kind in {"write", "delete"}:
            _, _, _, row_id, expected_version, *rest = event
            row_id = int(row_id)
            expected_version = int(expected_version)
            if row_id in rows and rows[row_id]["version"] == expected_version:
                rows[row_id]["version"] += 1
                rows[row_id]["deleted"] = kind == "delete"
                if kind == "write":
                    rows[row_id]["value"] = int(rest[0])
                if mode == "dual":
                    target[row_id] = dict(rows[row_id])
                valid = True
        elif kind in {"backfill", "repair"}:
            row_id = int(event[3])
            if row_id in rows:
                if kind == "repair" or target[row_id]["version"] <= rows[row_id]["version"]:
                    target[row_id] = dict(rows[row_id])
                    valid = True
        elif kind == "corrupt":
            _, _, _, row_id, version_delta, value_delta = event
            row_id = int(row_id)
            if row_id in target:
                target[row_id]["version"] = max(
                    0, target[row_id]["version"] + int(version_delta)
                )
                target[row_id]["value"] += int(value_delta)
                valid = True
        elif kind == "cutover":
            if all(rows[row_id] == target[row_id] for row_id in rows):
                mode = "target"
                valid = True
        elif kind == "rollback":
            if mode == "target":
                mode = "dual"
                valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    mismatches = sum(rows[row_id] != target[row_id] for row_id in rows)
    source_checksum = sum(
        row_id
        * (
            row["version"] * 101
            + row["value"]
            + (10_000 if row["deleted"] else 0)
        )
        for row_id, row in rows.items()
    )
    target_checksum = sum(
        row_id
        * (
            row["version"] * 101
            + row["value"]
            + (10_000 if row["deleted"] else 0)
        )
        for row_id, row in target.items()
    )
    return (
        f"mode={mode};epoch={epoch};mismatches={mismatches};"
        f"source_checksum={source_checksum};target_checksum={target_checksum};"
        f"source_deleted={sum(row['deleted'] for row in rows.values())};"
        f"target_deleted={sum(row['deleted'] for row in target.values())};"
        f"accepted={accepted};rejected={rejected}"
    )


def migration_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    known_ids: list[str] = []
    next_id = 1
    epoch = 1
    guessed_versions = {row_id: 0 for row_id in range(1, 21)}
    for _ in range(430):
        if rng.random() < 0.04:
            candidate = epoch + rng.choice([1, 1, 2, 0])
            events.append(("promote", candidate))
            epoch = max(epoch, candidate)
            continue
        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.14
            else f"m{next_id:04d}"
        )
        if event_id == f"m{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, 0, -1, 1])
        operation = rng.choices(
            [
                "write",
                "delete",
                "backfill",
                "repair",
                "corrupt",
                "cutover",
                "rollback",
            ],
            [0.29, 0.12, 0.2, 0.12, 0.1, 0.1, 0.07],
        )[0]
        row_id = rng.randint(1, 20)
        if operation in {"write", "delete"}:
            expected = guessed_versions[row_id] + rng.choice([0, 0, 0, -1, 1])
            if operation == "write":
                events.append(
                    (
                        operation,
                        event_epoch,
                        event_id,
                        row_id,
                        expected,
                        rng.randint(1, 999),
                    )
                )
            else:
                events.append(
                    (operation, event_epoch, event_id, row_id, expected)
                )
            if event_epoch == epoch and expected == guessed_versions[row_id]:
                guessed_versions[row_id] += 1
        elif operation in {"backfill", "repair"}:
            events.append((operation, event_epoch, event_id, row_id))
        elif operation == "corrupt":
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    row_id,
                    rng.choice([-2, -1, 1, 2]),
                    rng.randint(-20, 20),
                )
            )
        else:
            events.append((operation, event_epoch, event_id))

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})" for event in events
    )
    return text, migration_result(events)


def breaker_result(events: list[tuple[Any, ...]]) -> str:
    services = "ABCD"
    states = {
        service: {
            "state": "closed",
            "history": deque(maxlen=5),
            "threshold": 3,
            "window": 5,
            "cooldown": 7,
            "open_until": 0,
            "calls": 0,
            "blocked": 0,
            "successes": 0,
            "failures": 0,
            "trips": 0,
        }
        for service in services
    }
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0
    now = 0

    for event in events:
        kind = event[0]
        if kind == "tick":
            now = max(now, int(event[1]))
            continue

        event_id = str(event[1])
        if event_id in accepted_ids:
            rejected += 1
            continue

        valid = False
        if kind == "config":
            _, _, service, threshold, window, cooldown = event
            service = str(service)
            if (
                service in services
                and 1 <= int(threshold) <= int(window) <= 8
                and int(cooldown) > 0
            ):
                state = states[service]
                state["threshold"] = int(threshold)
                state["window"] = int(window)
                state["cooldown"] = int(cooldown)
                state["history"] = deque(
                    list(state["history"])[-int(window) :], maxlen=int(window)
                )
                valid = True
        elif kind == "call":
            _, _, event_time, service, outcome = event
            event_time = int(event_time)
            service = str(service)
            if service in services and event_time >= now and outcome in {"ok", "fail"}:
                now = event_time
                state = states[service]
                if state["state"] == "open" and now >= state["open_until"]:
                    state["state"] = "half"
                if state["state"] == "open":
                    state["blocked"] += 1
                else:
                    state["calls"] += 1
                    if outcome == "ok":
                        state["successes"] += 1
                    else:
                        state["failures"] += 1
                    if state["state"] == "half":
                        if outcome == "ok":
                            state["state"] = "closed"
                            state["history"].clear()
                        else:
                            state["state"] = "open"
                            state["open_until"] = now + state["cooldown"]
                            state["trips"] += 1
                    else:
                        state["history"].append(outcome)
                        if (
                            sum(value == "fail" for value in state["history"])
                            >= state["threshold"]
                        ):
                            state["state"] = "open"
                            state["open_until"] = now + state["cooldown"]
                            state["trips"] += 1
                valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    service_summary = ",".join(
        f"{service}={states[service]['state']}/{states[service]['calls']}/"
        f"{states[service]['blocked']}/{states[service]['trips']}"
        for service in services
    )
    return (
        f"{service_summary};now={now};"
        f"successes={sum(state['successes'] for state in states.values())};"
        f"failures={sum(state['failures'] for state in states.values())};"
        f"accepted={accepted};rejected={rejected}"
    )


def breaker_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    known_ids: list[str] = []
    next_id = 1
    now = 0
    for _ in range(450):
        if rng.random() < 0.07:
            now += rng.randint(1, 4)
            events.append(("tick", now))
            continue
        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.13
            else f"b{next_id:04d}"
        )
        if event_id == f"b{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        if rng.random() < 0.14:
            window = rng.randint(3, 8)
            events.append(
                (
                    "config",
                    event_id,
                    rng.choice("ABCD"),
                    rng.randint(1, window),
                    window,
                    rng.randint(3, 12),
                )
            )
        else:
            event_time = now + rng.choice([0, 0, 1, 2, -1])
            events.append(
                (
                    "call",
                    event_id,
                    event_time,
                    rng.choice("ABCD"),
                    rng.choice(["ok", "ok", "fail"]),
                )
            )
            now = max(now, event_time)

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, breaker_result(events)


def autoscaling_result(events: list[tuple[Any, ...]]) -> str:
    zones = {
        "A": {"desired": 6, "ready": 6, "max": 20, "demand": 5, "cooldown": 0},
        "B": {"desired": 6, "ready": 6, "max": 20, "demand": 5, "cooldown": 0},
        "C": {"desired": 6, "ready": 6, "max": 20, "demand": 5, "cooldown": 0},
    }
    epoch = 1
    now = 0
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0

    for event in events:
        kind = event[0]
        if kind == "tick":
            now = max(now, int(event[1]))
            continue
        if kind == "promote":
            candidate = int(event[1])
            if candidate <= epoch:
                rejected += 1
            else:
                epoch = candidate
                accepted += 1
            continue

        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            rejected += 1
            continue

        valid = False
        if kind == "demand":
            _, _, _, zone, amount = event
            zone = str(zone)
            if zone in zones and int(amount) >= 0:
                zones[zone]["demand"] = int(amount)
                valid = True
        elif kind == "scale":
            _, _, _, event_time, zone, desired = event
            event_time = int(event_time)
            zone = str(zone)
            desired = int(desired)
            if (
                zone in zones
                and event_time >= now
                and event_time >= zones[zone]["cooldown"]
                and 0 <= desired <= zones[zone]["max"]
            ):
                now = event_time
                zones[zone]["desired"] = desired
                zones[zone]["ready"] = min(zones[zone]["ready"], desired)
                zones[zone]["cooldown"] = now + 5
                valid = True
        elif kind == "ready":
            _, _, _, zone, amount = event
            zone = str(zone)
            amount = int(amount)
            if zone in zones and 0 <= amount <= zones[zone]["desired"]:
                zones[zone]["ready"] = amount
                valid = True
        elif kind == "fail":
            _, _, _, zone, amount = event
            zone = str(zone)
            amount = int(amount)
            if zone in zones and 0 <= amount <= zones[zone]["ready"]:
                zones[zone]["ready"] -= amount
                valid = True
        elif kind == "limit":
            _, _, _, zone, maximum = event
            zone = str(zone)
            maximum = int(maximum)
            if (
                zone in zones
                and maximum >= zones[zone]["desired"]
                and maximum <= 30
            ):
                zones[zone]["max"] = maximum
                valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    summary = ",".join(
        f"{zone}={state['desired']}/{state['ready']}/{state['demand']}/{state['max']}"
        for zone, state in zones.items()
    )
    deficit = sum(max(0, state["demand"] - state["ready"]) for state in zones.values())
    return (
        f"{summary};epoch={epoch};now={now};deficit={deficit};"
        f"accepted={accepted};rejected={rejected}"
    )


def autoscaling_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    known_ids: list[str] = []
    next_id = 1
    epoch = 1
    now = 0
    for _ in range(430):
        choice = rng.random()
        if choice < 0.05:
            now += rng.randint(1, 4)
            events.append(("tick", now))
            continue
        if choice < 0.09:
            candidate = epoch + rng.choice([1, 1, 2, 0])
            events.append(("promote", candidate))
            epoch = max(epoch, candidate)
            continue
        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.14
            else f"a{next_id:04d}"
        )
        if event_id == f"a{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, 0, -1, 1])
        operation = rng.choices(
            ["demand", "scale", "ready", "fail", "limit"],
            [0.22, 0.28, 0.2, 0.18, 0.12],
        )[0]
        zone = rng.choice("ABC")
        if operation == "demand":
            events.append(
                (operation, event_epoch, event_id, zone, rng.randint(0, 25))
            )
        elif operation == "scale":
            event_time = now + rng.choice([0, 0, 1, 2, -1])
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    event_time,
                    zone,
                    rng.randint(0, 25),
                )
            )
            now = max(now, event_time)
        elif operation in {"ready", "fail"}:
            events.append(
                (operation, event_epoch, event_id, zone, rng.randint(0, 22))
            )
        else:
            events.append(
                (operation, event_epoch, event_id, zone, rng.randint(5, 30))
            )

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, autoscaling_result(events)


CACHE_DEPS = {
    "A": (),
    "B": (),
    "C": ("A",),
    "D": ("A", "B"),
    "E": ("C",),
    "F": ("C", "D"),
    "G": ("E", "F"),
    "H": ("D", "G"),
}


def cache_result(events: list[tuple[Any, ...]]) -> str:
    backing = {
        key: {"version": 0, "value": index * 10}
        for index, key in enumerate(CACHE_DEPS, start=1)
    }
    cache: dict[str, dict[str, Any]] = {}
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0
    hits = 0
    misses = 0
    invalidations = 0

    dependents = {
        key: {
            candidate
            for candidate in CACHE_DEPS
            if key in CACHE_DEPS[candidate]
        }
        for key in CACHE_DEPS
    }

    def invalidate(root: str) -> None:
        nonlocal invalidations
        queue = [root]
        seen = set()
        while queue:
            key = queue.pop()
            if key in seen:
                continue
            seen.add(key)
            if key in cache:
                del cache[key]
                invalidations += 1
            queue.extend(dependents[key])

    def valid(key: str) -> bool:
        entry = cache.get(key)
        if entry is None or entry["version"] != backing[key]["version"]:
            return False
        # Validity is version-based only. The spec makes `write` the sole
        # invalidation trigger and scopes `evict` to a single entry, so an
        # evicted dependency must not invalidate entries that already
        # snapshotted its value.
        return all(
            entry["dep_versions"][dep] == backing[dep]["version"]
            for dep in CACHE_DEPS[key]
        )

    for event in events:
        kind = event[0]
        event_id = str(event[1])
        if event_id in accepted_ids:
            rejected += 1
            continue

        valid_event = False
        if kind == "write":
            _, _, key, value = event
            key = str(key)
            if key in backing:
                backing[key]["version"] += 1
                backing[key]["value"] = int(value)
                invalidate(key)
                valid_event = True
        elif kind == "fill":
            key = str(event[2])
            if key in backing and all(valid(dep) for dep in CACHE_DEPS[key]):
                cache[key] = {
                    "version": backing[key]["version"],
                    "value": backing[key]["value"]
                    + sum(cache[dep]["value"] for dep in CACHE_DEPS[key]),
                    "dep_versions": {
                        dep: backing[dep]["version"] for dep in CACHE_DEPS[key]
                    },
                }
                valid_event = True
        elif kind == "read":
            key = str(event[2])
            if key in backing:
                if valid(key):
                    hits += 1
                else:
                    misses += 1
                valid_event = True
        elif kind == "evict":
            key = str(event[2])
            if key in backing:
                if key in cache:
                    del cache[key]
                valid_event = True

        if valid_event:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    summary = ",".join(
        (
            f"{key}=-"
            if not valid(key)
            else f"{key}={cache[key]['version']}/{cache[key]['value']}"
        )
        for key in CACHE_DEPS
    )
    return (
        f"{summary};hits={hits};misses={misses};invalidations={invalidations};"
        f"accepted={accepted};rejected={rejected}"
    )


def cache_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    known_ids: list[str] = []
    next_id = 1
    for _ in range(440):
        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.14
            else f"c{next_id:04d}"
        )
        if event_id == f"c{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        operation = rng.choices(
            ["write", "fill", "read", "evict"], [0.23, 0.3, 0.34, 0.13]
        )[0]
        key = rng.choice(list(CACHE_DEPS))
        if operation == "write":
            events.append((operation, event_id, key, rng.randint(1, 999)))
        else:
            events.append((operation, event_id, key))

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, cache_result(events)


def saga_result(events: list[tuple[Any, ...]]) -> str:
    orders: dict[str, dict[str, Any]] = {}
    epoch = 1
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0
    charges = 0
    refunds = 0
    reserves = 0
    releases = 0
    shipments = 0

    def compensate(order: dict[str, Any]) -> None:
        nonlocal refunds, releases
        if order["charged"] and not order["refunded"]:
            order["refunded"] = True
            refunds += 1
        if order["reserved"] and not order["released"]:
            order["released"] = True
            releases += 1

    for event in events:
        kind = event[0]
        if kind == "promote":
            candidate = int(event[1])
            if candidate <= epoch:
                rejected += 1
            else:
                epoch = candidate
                accepted += 1
            continue

        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            rejected += 1
            continue

        valid = False
        if kind == "start":
            _, _, _, order_id, generation, amount = event
            order_id = str(order_id)
            generation = int(generation)
            current = orders.get(order_id)
            if current is None or (
                current["state"] in {"failed", "cancelled", "complete"}
                and generation > current["generation"]
            ):
                orders[order_id] = {
                    "generation": generation,
                    "amount": int(amount),
                    "state": "started",
                    "reserved": False,
                    "charged": False,
                    "shipped": False,
                    "released": False,
                    "refunded": False,
                }
                valid = True
        else:
            order_id = str(event[3])
            generation = int(event[4])
            order = orders.get(order_id)
            if order is not None and generation == order["generation"]:
                if kind == "reserve" and order["state"] == "started":
                    order["reserved"] = True
                    order["state"] = "reserved"
                    reserves += 1
                    valid = True
                elif kind == "charge" and order["state"] == "reserved":
                    order["charged"] = True
                    order["state"] = "charged"
                    charges += order["amount"]
                    valid = True
                elif kind == "ship" and order["state"] == "charged":
                    order["shipped"] = True
                    order["state"] = "shipped"
                    shipments += 1
                    valid = True
                elif kind == "complete" and order["state"] == "shipped":
                    order["state"] = "complete"
                    valid = True
                elif kind in {"fail", "cancel"} and order["state"] not in {
                    "failed",
                    "cancelled",
                    "complete",
                }:
                    compensate(order)
                    order["state"] = "failed" if kind == "fail" else "cancelled"
                    valid = True

        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    states = Counter(order["state"] for order in orders.values())
    return (
        f"epoch={epoch};started={states['started']};reserved={states['reserved']};"
        f"charged={states['charged']};shipped={states['shipped']};"
        f"complete={states['complete']};failed={states['failed']};"
        f"cancelled={states['cancelled']};charges={charges};refunds={refunds};"
        f"reserves={reserves};releases={releases};shipments={shipments};"
        f"accepted={accepted};rejected={rejected}"
    )


def saga_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    known_ids: list[str] = []
    next_id = 1
    epoch = 1
    generations = {f"O{index:02d}": 0 for index in range(1, 21)}
    for _ in range(450):
        if rng.random() < 0.04:
            candidate = epoch + rng.choice([1, 1, 2, 0])
            events.append(("promote", candidate))
            epoch = max(epoch, candidate)
            continue
        event_id = (
            rng.choice(known_ids)
            if known_ids and rng.random() < 0.14
            else f"s{next_id:04d}"
        )
        if event_id == f"s{next_id:04d}":
            known_ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, 0, -1, 1])
        order_id = rng.choice(list(generations))
        operation = rng.choices(
            ["start", "reserve", "charge", "ship", "complete", "fail", "cancel"],
            [0.2, 0.18, 0.17, 0.14, 0.1, 0.12, 0.09],
        )[0]
        if operation == "start":
            generation = generations[order_id] + rng.choice([1, 1, 1, 0, 2])
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    order_id,
                    generation,
                    rng.randrange(10, 201, 10),
                )
            )
            if event_epoch == epoch:
                generations[order_id] = max(generations[order_id], generation)
        else:
            generation = generations[order_id] + rng.choice([0, 0, 0, -1, 1])
            events.append(
                (operation, event_epoch, event_id, order_id, generation)
            )

    text = "\n".join(
        f"{event[0]}({','.join(str(value) for value in event[1:])})"
        for event in events
    )
    return text, saga_result(events)


def generated_files() -> dict[Path, str]:
    definitions = {
        "raft_log_reconciliation_xxl.md": (
            "Staff XXL Replicated Log Reconciliation",
            "Reconcile leader epochs, replication, truncation, and quorum commits",
            """
Five nodes `A` through `E` start with empty logs, term 0, no leader, and commit
index 0.

- `elect(term,node)` succeeds only with a strictly higher term.
- Other operations require current term, a leader, and an unused accepted ID.
- `append(term,id,value)` appends `(term,value)` to the leader log.
- `replicate(term,id,node,through)` replaces a non-leader log with the leader
  prefix through that inclusive logical length; `through` may be zero. It is
  invalid when `node` is the leader or `through` exceeds the leader log length.
- `truncate(term,id,node,through)` truncates a non-leader after `through`. It is
  invalid when `node` is the leader, `through` is below commit index, or
  `through` exceeds that node's log length. It never clamps.
- `commit(term,id,index)` sets commit to `index`. It is valid only when `index`
  is above the current commit, does not exceed the leader log length, and at
  least three node logs, counting the leader, exactly match leader prefix through
  `index`.
- Elections have no IDs. Every successful election or ID-bearing operation
  increments `accepted`. Every rejected election or invalid ID-bearing
  operation increments `rejected`. Invalid operations do not consume IDs.

Log checksum is `sum(index*(entry_term*31+value)) mod 100003`, with one-based
indices. Output exactly:
`term=<n>;leader=<node>;commit=<n>;committed_checksum=<n>;A=<len>/<checksum>,B=<len>/<checksum>,C=<len>/<checksum>,D=<len>/<checksum>,E=<len>/<checksum>;accepted=<n>;rejected=<n>`.
""",
            [raft_case(40100 + index * 97) for index in range(3)],
        ),
        "geo_replication_reconciliation_xxl.md": (
            "Staff XXL Geo Replication Reconciliation",
            "Reconcile multi-region writes, tombstones, and anti-entropy merges",
            """
Regions `A`, `B`, and `C` store keys `k1` through `k8`. Every value version is
`(counter,origin)`, ordered lexicographically.

- Every accepted `put(id,region,key,value)` or `delete(id,region,key)` sets the
  region clock to `max(current region clock, largest counter for that key
  visible anywhere) + 1`, then writes a value or tombstone.
- `sync(id,source,target,key)` and `syncall(id,source,target)` copy only versions
  newer than target versions. A valid sync is accepted even when it changes
  nothing.
- Duplicate IDs and malformed same-region syncs are invalid and do not consume
  IDs.
- Every valid operation increments `accepted`; every invalid or duplicate-ID
  operation increments `rejected`.

Resolve each key using highest version across regions. Render tombstones as `X`,
missing keys as `-`, and versions as `<counter><origin>/<value>`. `divergent`
counts keys whose three stored versions are not identical.

Output exactly:
`k1=...,k2=...,k3=...,k4=...,k5=...,k6=...,k7=...,k8=...;clocks=A<n>,B<n>,C<n>;divergent=<n>;tombstones=<n>;accepted=<n>;rejected=<n>`.
""",
            [geo_case(41100 + index * 101) for index in range(3)],
        ),
        "hierarchical_quota_reconciliation_xxl.md": (
            "Staff XXL Hierarchical Quota Reconciliation",
            "Reconcile project, team, and organization quota leases",
            """
Projects `A1,A2,B1,B2,C1,C2` start at limit 180. Team limits are 300 and
organization limit is 780. Epoch starts at 1 and time at 0.

- `tick(t)` advances time and expires active leases when `expiry<time`.
- `promote(epoch)` requires a higher epoch and fences every active lease.
- Other operations require current epoch and an unused accepted ID.
- `grant(epoch,id,project,amount,expiry)` requires `expiry>time` and enough
  active capacity at project, team, and organization levels.
- `consume` and `release` target active grant IDs.
- `resize` requires limit 60..300 and cannot go below active project usage.
- Invalid operations do not consume IDs.
- `tick` changes time but affects neither counter. A successful `promote` or
  valid ID-bearing operation increments `accepted`; a rejected `promote` or
  invalid ID-bearing operation increments `rejected`.

Output exactly:
`A1=<usage>/<limit>,A2=<usage>/<limit>,B1=<usage>/<limit>,B2=<usage>/<limit>,C1=<usage>/<limit>,C2=<usage>/<limit>;epoch=<n>;now=<n>;active=<n>;consumed=<n>;released=<n>;expired=<n>;fenced=<n>;accepted=<n>;rejected=<n>`.
""",
            [quota_case(42100 + index * 103) for index in range(3)],
        ),
        "online_migration_state_reconciliation_xxl.md": (
            "Staff XXL Online Migration State Reconciliation",
            "Reconcile dual writes, backfills, corruption, repair, and cutover",
            """
Rows 1..20 start in source and target at version 0, value `row*3`, not deleted.
Mode starts `dual`, epoch 1.

- `promote(epoch)` requires a higher epoch and resets mode to `dual`.
- Other operations require current epoch and an unused accepted ID.
- `write` and `delete` require exact source version, increment it, and mirror to
  target only in `dual` mode. `write` sets the value and clears the deleted flag.
  `delete` sets the deleted flag and keeps the value.
- `backfill` copies source when target version is not newer. A newer target
  makes the backfill invalid: increment `rejected`, do not copy, and do not
  consume its ID. It is not an accepted no-op. `repair` always copies source.
- `corrupt` adjusts target version (floor 0) and value by supplied deltas.
- `cutover` is valid only when every row matches, including when mode is already
  `target`, and sets mode to `target`. `rollback` is valid only in `target` mode
  and sets mode to `dual`.
- Invalid operations do not consume IDs.
- A successful `promote` or valid ID-bearing operation increments `accepted`;
  a rejected `promote` or invalid ID-bearing operation increments `rejected`.

Checksum is `sum(row_id*(version*101+value+(10000 if deleted else 0)))`.
Output exactly:
`mode=<dual|target>;epoch=<n>;mismatches=<n>;source_checksum=<n>;target_checksum=<n>;source_deleted=<n>;target_deleted=<n>;accepted=<n>;rejected=<n>`.
""",
            [migration_case(43100 + index * 107) for index in range(3)],
        ),
        "circuit_breaker_reconciliation_xxl.md": (
            "Staff XXL Circuit Breaker Reconciliation",
            "Reconcile breaker windows, half-open probes, retries, and configs",
            """
Services `A..D` start closed with threshold 3, window 5, cooldown 7.

- `tick(t)` advances global time.
- Other operations require an unused accepted ID.
- `config` requires `1<=threshold<=window<=8` and positive cooldown, retaining
  only the newest history fitting the new window.
- `call(id,time,service,outcome)` requires nondecreasing time. At or after an
  open deadline, breaker becomes half-open before the call.
- Calls while still open are accepted but blocked. Half-open success closes and
  clears history; failure reopens. Closed calls append outcome and open once
  failures in current window reach threshold.
- Invalid operations do not consume IDs.
- `calls`, `successes`, and `failures` count only non-blocked calls. `tick`
  affects neither acceptance counter. Every valid config or call, including a
  blocked call, increments `accepted`; every invalid or duplicate-ID operation
  increments `rejected`.

Output exactly:
`A=<state>/<calls>/<blocked>/<trips>,B=<state>/<calls>/<blocked>/<trips>,C=<state>/<calls>/<blocked>/<trips>,D=<state>/<calls>/<blocked>/<trips>;now=<n>;successes=<n>;failures=<n>;accepted=<n>;rejected=<n>`.
""",
            [breaker_case(44100 + index * 109) for index in range(3)],
        ),
        "zonal_autoscaling_reconciliation_xxl.md": (
            "Staff XXL Zonal Autoscaling Reconciliation",
            "Reconcile demand, scaling cooldowns, readiness, failures, and limits",
            """
Zones `A..C` start desired=6, ready=6, max=20, demand=5. Epoch starts 1,
time 0.

- `tick(t)` advances time. `promote(epoch)` requires a higher epoch.
- Other operations require current epoch and an unused accepted ID.
- `demand` sets nonnegative demand.
- `scale(epoch,id,time,zone,desired)` requires `time` at or after the current
  time, `time` at or after the end of the zone cooldown, and `0<=desired<=max`.
  An accepted `scale` sets the current time to `time` and ends the zone
  cooldown at `time + 5`. Scaling down also caps readiness to
  `min(current ready, new desired)`.
- `ready` sets readiness between 0 and desired. `fail` subtracts its amount
  from ready and is invalid when the amount exceeds ready. `limit` may not fall
  below desired and may not exceed 30.
- Invalid operations do not consume IDs.
- `tick` affects neither acceptance counter. A successful `promote` or valid
  ID-bearing operation increments `accepted`; a rejected `promote` or invalid
  ID-bearing operation increments `rejected`.

Per zone output is `desired/ready/demand/max`; deficit sums
`max(0,demand-ready)`.

Output exactly:
`A=<desired>/<ready>/<demand>/<max>,B=<desired>/<ready>/<demand>/<max>,C=<desired>/<ready>/<demand>/<max>;epoch=<n>;now=<n>;deficit=<n>;accepted=<n>;rejected=<n>`.
""",
            [autoscaling_case(45100 + index * 113) for index in range(3)],
        ),
        "cache_dependency_reconciliation_xxl.md": (
            "Staff XXL Cache Dependency Reconciliation",
            "Reconcile cache fills, dependency invalidation, reads, and eviction",
            """
Backing keys `A..H` start at version 0 and values 10..80. Dependencies are:
`C<-A`, `D<-A,B`, `E<-C`, `F<-C,D`, `G<-E,F`, `H<-D,G`.

- Other keys have no dependencies. Operations require unused accepted IDs.
- `write(id,key,value)` increments backing version and recursively invalidates
  cached key plus all dependents.
- `fill(id,key)` requires every direct dependency currently cached and valid.
  It caches own backing value plus direct dependency cached values and records
  dependency versions.
- `read` counts hit only for a currently valid entry, otherwise miss. `evict`
  removes an entry if present. Valid reads/evictions are accepted either way.
- Invalid fills and duplicate IDs do not consume IDs.
- Every valid operation increments `accepted`; every invalid or duplicate-ID
  operation increments `rejected`.

Output exactly:
`A=<version/value|->,B=<version/value|->,C=<version/value|->,D=<version/value|->,E=<version/value|->,F=<version/value|->,G=<version/value|->,H=<version/value|->;hits=<n>;misses=<n>;invalidations=<n>;accepted=<n>;rejected=<n>`.
""",
            [cache_case(46100 + index * 127) for index in range(3)],
        ),
        "saga_compensation_reconciliation_xxl.md": (
            "Staff XXL Saga Compensation Reconciliation",
            "Reconcile order generations, workflow stages, and compensation",
            """
Orders are absent initially; epoch starts at 1.

- `promote(epoch)` requires a higher epoch.
- Other operations require current epoch and an unused accepted ID.
- `start` creates an absent order, or replaces a terminal order only with a
  higher generation.
- Valid order sequence is `started -> reserved -> charged -> shipped ->
  complete`, with exact generation checks.
- `fail` or `cancel` is valid only before terminal state. It refunds once if the
  current generation was ever charged and releases once if it was ever reserved,
  even when the order has advanced past that state, so a `shipped` order gets
  both. It then enters corresponding terminal state. Charge total adds order amount; refund count counts compensations, not
  money.
- Invalid operations do not consume IDs.
- A successful `promote` or valid ID-bearing operation increments `accepted`;
  a rejected `promote` or invalid ID-bearing operation increments `rejected`.
- `reserves` and `shipments` count successful workflow transitions over the
  full history. `refunds` and `releases` count compensation actions.
- `charges` is the cumulative monetary amount of successful charge operations,
  not their count. Refunds do not subtract from this cumulative charge total.

Output exactly:
`epoch=<n>;started=<n>;reserved=<n>;charged=<n>;shipped=<n>;complete=<n>;failed=<n>;cancelled=<n>;charges=<n>;refunds=<n>;reserves=<n>;releases=<n>;shipments=<n>;accepted=<n>;rejected=<n>`.
""",
            [saga_case(47100 + index * 131) for index in range(3)],
        ),
    }
    return {
        PROBLEMS
        / filename: render_problem(
            name,
            description,
            problem,
            cases,
            exact=filename == "online_migration_state_reconciliation_xxl.md",
        )
        for filename, (name, description, problem, cases) in definitions.items()
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changed = []
    for path, content in generated_files().items():
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            changed.append(path)
            if not args.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    if args.check and changed:
        for path in changed:
            print(path.relative_to(ROOT))
        raise SystemExit(1)
    print(
        f"{'Checked' if args.check else 'Generated'} {len(generated_files())} file(s)"
    )


if __name__ == "__main__":
    main()
