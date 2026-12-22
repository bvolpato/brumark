#!/usr/bin/env -S uv run python
"""Generate large cross-referenced staff reconciliation problems."""

from __future__ import annotations

import argparse
import random
from pathlib import Path
from typing import Any


ROOT = Path(__file__).parent.parent
PROBLEMS = ROOT / "problems" / "engineering_analysis"
GENERATED_BY = "scripts/generate_staff_reconciliation_problems.py"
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

# Test Cases

{rendered}
"""


def inventory_result(initial: dict[str, int], events: list[tuple[Any, ...]]) -> str:
    stock = initial.copy()
    epoch = 1
    now = 0
    accepted_ids: set[str] = set()
    reservations: dict[str, dict[str, Any]] = {}
    reversed_targets: set[str] = set()

    def expire() -> None:
        for reservation in reservations.values():
            if reservation["state"] == "active" and reservation["expiry"] < now:
                stock[reservation["sku"]] += reservation["qty"]
                reservation["state"] = "expired"

    for event in events:
        kind = event[0]
        if kind == "tick":
            now = max(now, int(event[1]))
            expire()
            continue
        if kind == "promote":
            new_epoch = int(event[1])
            if new_epoch <= epoch:
                continue
            epoch = new_epoch
            for reservation in reservations.values():
                if reservation["state"] == "active" and reservation["epoch"] < epoch:
                    stock[reservation["sku"]] += reservation["qty"]
                    reservation["state"] = "fenced"
            continue

        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            continue

        if kind == "reserve":
            _, _, _, sku, quantity, expiry = event
            quantity = int(quantity)
            if int(expiry) <= now or stock[str(sku)] < quantity:
                continue
            stock[str(sku)] -= quantity
            reservations[event_id] = {
                "sku": str(sku),
                "qty": quantity,
                "expiry": int(expiry),
                "epoch": epoch,
                "state": "active",
            }
        elif kind in {"commit", "release", "reverse"}:
            target_id = str(event[3])
            target = reservations.get(target_id)
            if target is None:
                continue
            if kind == "commit":
                if target["state"] != "active" or target["epoch"] != epoch:
                    continue
                target["state"] = "committed"
            elif kind == "release":
                if target["state"] != "active" or target["epoch"] != epoch:
                    continue
                stock[target["sku"]] += target["qty"]
                target["state"] = "released"
            else:
                if target["state"] != "committed" or target_id in reversed_targets:
                    continue
                stock[target["sku"]] += target["qty"]
                reversed_targets.add(target_id)
                target["state"] = "reversed"
        else:
            _, _, _, sku, delta = event
            if stock[str(sku)] + int(delta) < 0:
                continue
            stock[str(sku)] += int(delta)
        accepted_ids.add(event_id)

    expire()
    counts = {
        state: sum(
            reservation["state"] == state for reservation in reservations.values()
        )
        for state in [
            "active",
            "committed",
            "released",
            "expired",
            "fenced",
            "reversed",
        ]
    }
    return (
        ";".join(f"{sku}={stock[sku]}" for sku in sorted(stock))
        + f";epoch={epoch};now={now}"
        + "".join(f";{state}={counts[state]}" for state in counts)
        + f";accepted={len(accepted_ids)}"
    )


def inventory_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    skus = list("ABCDE")
    initial = {sku: rng.randrange(250, 501, 10) for sku in skus}
    events: list[tuple[Any, ...]] = []
    reservation_ids: list[str] = []
    event_ids: list[str] = []
    epoch = 1
    now = 0
    next_id = 1
    for _ in range(600):
        choice = rng.random()
        if choice < 0.06:
            now += rng.randint(1, 5)
            events.append(("tick", now))
            continue
        if choice < 0.1:
            epoch += rng.choice([1, 1, 2])
            events.append(("promote", epoch))
            continue
        event_id = (
            rng.choice(event_ids)
            if event_ids and rng.random() < 0.18
            else f"e{next_id:03d}"
        )
        if event_id == f"e{next_id:03d}":
            event_ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, -1, 1])
        operation = rng.choices(
            ["reserve", "commit", "release", "reverse", "adjust"],
            [0.38, 0.17, 0.15, 0.12, 0.18],
        )[0]
        if operation == "reserve":
            reservation_ids.append(event_id)
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    rng.choice(skus),
                    rng.randrange(5, 81, 5),
                    now + rng.randint(-2, 15),
                )
            )
        elif operation in {"commit", "release", "reverse"}:
            target = (
                rng.choice(reservation_ids)
                if reservation_ids
                else f"e{rng.randint(1, 5):03d}"
            )
            events.append((operation, event_epoch, event_id, target))
        else:
            events.append(
                (
                    operation,
                    event_epoch,
                    event_id,
                    rng.choice(skus),
                    rng.randrange(-60, 81, 5),
                )
            )
    lines = [
        "Start: epoch=1;time=0;" + ";".join(f"{sku}={initial[sku]}" for sku in skus),
        *[
            f"{event[0]}({','.join(str(value) for value in event[1:])})"
            for event in events
        ],
    ]
    return "\n".join(lines), inventory_result(initial, events)


def cdc_result(
    initial: dict[int, dict[str, Any]], events: list[tuple[Any, ...]]
) -> str:
    rows = {key: value.copy() for key, value in initial.items()}
    epoch = 1
    accepted: dict[str, list[tuple[int, dict[str, Any], dict[str, Any]]]] = {}
    undone: set[str] = set()

    for event in events:
        kind = event[0]
        if kind == "promote":
            epoch = max(epoch, int(event[1]))
            continue
        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted:
            continue

        changes: list[tuple[int, dict[str, Any], dict[str, Any]]] = []
        if kind in {"set", "delete", "restore"}:
            key = int(event[3])
            expected_version = int(event[4])
            row = rows[key]
            if row["version"] != expected_version:
                continue
            before = row.copy()
            if kind == "set":
                if row["deleted"]:
                    continue
                row["value"] = int(event[5])
            elif kind == "delete":
                if row["deleted"]:
                    continue
                row["deleted"] = True
            else:
                if not row["deleted"]:
                    continue
                row["deleted"] = False
                row["value"] = int(event[5])
            row["version"] += 1
            changes.append((key, before, row.copy()))
        elif kind == "swap":
            left = int(event[3])
            left_version = int(event[4])
            right = int(event[5])
            right_version = int(event[6])
            if (
                left == right
                or rows[left]["version"] != left_version
                or rows[right]["version"] != right_version
                or rows[left]["deleted"]
                or rows[right]["deleted"]
            ):
                continue
            left_before = rows[left].copy()
            right_before = rows[right].copy()
            rows[left]["value"], rows[right]["value"] = (
                rows[right]["value"],
                rows[left]["value"],
            )
            rows[left]["version"] += 1
            rows[right]["version"] += 1
            changes.extend(
                [
                    (left, left_before, rows[left].copy()),
                    (right, right_before, rows[right].copy()),
                ]
            )
        else:
            target_id = str(event[3])
            target_changes = accepted.get(target_id)
            if not target_changes or target_id in undone:
                continue
            if any(rows[key] != after for key, _before, after in target_changes):
                continue
            for key, before, _after in target_changes:
                rows[key] = before.copy()
            undone.add(target_id)
        accepted[event_id] = changes

    formatted = ",".join(
        f"{key}={row['value']}/{row['version']}/"
        f"{'deleted' if row['deleted'] else 'active'}"
        for key, row in sorted(rows.items())
    )
    return f"{formatted};epoch={epoch};accepted={len(accepted)};undone={len(undone)}"


def cdc_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    initial = {
        key: {
            "value": rng.randint(1, 99),
            "version": rng.randint(0, 8),
            "deleted": rng.random() < 0.18,
        }
        for key in range(1, 31)
    }
    events: list[tuple[Any, ...]] = []
    event_ids: list[str] = []
    accepted_targets: list[str] = []
    epoch = 1
    next_id = 1
    for _ in range(600):
        if rng.random() < 0.06:
            epoch += rng.choice([1, 1, 2])
            events.append(("promote", epoch))
            continue
        event_id = (
            rng.choice(event_ids)
            if event_ids and rng.random() < 0.18
            else f"c{next_id:03d}"
        )
        if event_id == f"c{next_id:03d}":
            event_ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, -1, 1])
        kind = rng.choices(
            ["set", "delete", "restore", "swap", "undo"],
            [0.32, 0.16, 0.14, 0.22, 0.16],
        )[0]
        key = rng.randint(1, 30)
        version = rng.randint(0, 25)
        if kind in {"set", "restore"}:
            events.append(
                (kind, event_epoch, event_id, key, version, rng.randint(1, 99))
            )
        elif kind == "delete":
            events.append((kind, event_epoch, event_id, key, version))
        elif kind == "swap":
            events.append(
                (
                    kind,
                    event_epoch,
                    event_id,
                    key,
                    version,
                    rng.randint(1, 30),
                    rng.randint(0, 25),
                )
            )
        else:
            target = rng.choice(accepted_targets or event_ids) if event_ids else "c001"
            events.append((kind, event_epoch, event_id, target))
        accepted_targets.append(event_id)
    start = ",".join(
        f"{key}={row['value']}/{row['version']}/"
        f"{'deleted' if row['deleted'] else 'active'}"
        for key, row in initial.items()
    )
    lines = [
        f"Start: epoch=1;{start}",
        *[
            f"{event[0]}({','.join(str(value) for value in event[1:])})"
            for event in events
        ],
    ]
    return "\n".join(lines), cdc_result(initial, events)


def rollout_result(
    initial: dict[str, dict[str, Any]], events: list[tuple[Any, ...]]
) -> str:
    services = {name: state.copy() for name, state in initial.items()}
    epoch = 1
    accepted_ids: set[str] = set()
    accepted = 0
    rejected = 0
    promoted = 0
    rolled_back = 0

    for event in events:
        kind = event[0]
        if kind == "epoch":
            new_epoch = int(event[1])
            if new_epoch > epoch:
                epoch = new_epoch
                for service in services.values():
                    service["candidate"] = None
                    service["traffic"] = 0
                    service["healthy"] = False
                accepted += 1
            else:
                rejected += 1
            continue
        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            rejected += 1
            continue
        service = services[str(event[3])]
        valid = False
        if kind == "stage":
            version = int(event[4])
            capacity = int(event[5])
            if service["candidate"] is None and version > service["stable"]:
                service["candidate"] = version
                service["capacity"] = capacity
                service["traffic"] = 0
                service["healthy"] = False
                valid = True
        elif kind == "health":
            version = int(event[4])
            if service["candidate"] == version:
                service["healthy"] = bool(int(event[5]))
                valid = True
        elif kind == "shift":
            traffic = int(event[4])
            if (
                service["candidate"] is not None
                and service["healthy"]
                and 0 <= traffic <= 100
                and service["capacity"] >= math_ceil(service["demand"] * traffic, 100)
            ):
                service["traffic"] = traffic
                valid = True
        elif kind == "demand":
            demand = int(event[4])
            if service["candidate"] is None or service["capacity"] >= math_ceil(
                demand * service["traffic"], 100
            ):
                service["demand"] = demand
                valid = True
        elif kind == "promote":
            if (
                service["candidate"] is not None
                and service["healthy"]
                and service["traffic"] == 100
            ):
                service["stable"] = service["candidate"]
                service["candidate"] = None
                service["traffic"] = 0
                service["healthy"] = False
                promoted += 1
                valid = True
        else:
            if service["candidate"] is not None:
                service["candidate"] = None
                service["traffic"] = 0
                service["healthy"] = False
                rolled_back += 1
                valid = True
        if valid:
            accepted_ids.add(event_id)
            accepted += 1
        else:
            rejected += 1

    stable = ",".join(
        f"{name}=v{state['stable']}" for name, state in sorted(services.items())
    )
    candidates = sum(state["candidate"] is not None for state in services.values())
    traffic = sum(state["traffic"] for state in services.values())
    demand = sum(state["demand"] for state in services.values())
    return (
        f"{stable};epoch={epoch};candidates={candidates};traffic={traffic};"
        f"demand={demand};promoted={promoted};rolled_back={rolled_back};"
        f"accepted={accepted};rejected={rejected}"
    )


def math_ceil(numerator: int, denominator: int) -> int:
    return -(-numerator // denominator)


def rollout_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    service_names = list("ABCDEFGH")
    initial = {
        name: {
            "stable": rng.randint(1, 4),
            "candidate": None,
            "capacity": 0,
            "traffic": 0,
            "healthy": False,
            "demand": rng.randint(80, 180),
        }
        for name in service_names
    }
    events: list[tuple[Any, ...]] = []
    ids: list[str] = []
    epoch = 1
    next_id = 1
    for _ in range(600):
        if rng.random() < 0.05:
            epoch += rng.choice([1, 1, 2])
            events.append(("epoch", epoch))
            continue
        event_id = rng.choice(ids) if ids and rng.random() < 0.15 else f"d{next_id:03d}"
        if event_id == f"d{next_id:03d}":
            ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, -1, 1])
        service = rng.choice(service_names)
        kind = rng.choices(
            ["stage", "health", "shift", "demand", "promote", "rollback"],
            [0.22, 0.18, 0.2, 0.14, 0.12, 0.14],
        )[0]
        if kind == "stage":
            events.append(
                (
                    kind,
                    event_epoch,
                    event_id,
                    service,
                    rng.randint(2, 9),
                    rng.randint(40, 220),
                )
            )
        elif kind == "health":
            events.append(
                (
                    kind,
                    event_epoch,
                    event_id,
                    service,
                    rng.randint(2, 9),
                    rng.randint(0, 1),
                )
            )
        elif kind in {"shift", "demand"}:
            value = (
                rng.choice([0, 10, 25, 50, 75, 100])
                if kind == "shift"
                else rng.randint(60, 240)
            )
            events.append((kind, event_epoch, event_id, service, value))
        else:
            events.append((kind, event_epoch, event_id, service))
    start = ";".join(
        f"{name}=v{state['stable']}/demand{state['demand']}"
        for name, state in initial.items()
    )
    lines = [
        f"Start: epoch=1;{start}",
        *[
            f"{event[0]}({','.join(str(value) for value in event[1:])})"
            for event in events
        ],
    ]
    return "\n".join(lines), rollout_result(initial, events)


def incident_result(events: list[tuple[Any, ...]]) -> str:
    epoch = 1
    accepted_ids: set[str] = set()
    incidents: dict[int, dict[str, Any]] = {}
    merged = 0

    for event in events:
        kind = event[0]
        if kind == "epoch":
            epoch = max(epoch, int(event[1]))
            continue
        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            continue
        incident_id = int(event[3])
        valid = False
        if kind == "open":
            generation = int(event[4])
            current = incidents.get(incident_id)
            if current is None or generation > current["generation"]:
                incidents[incident_id] = {
                    "generation": generation,
                    "severity": int(event[5]),
                    "owner": str(event[6]),
                    "status": "open",
                    "pages": 1,
                }
                valid = True
        else:
            incident = incidents.get(incident_id)
            generation = int(event[4])
            if incident is None or incident["generation"] != generation:
                continue
            if kind == "ack" and incident["status"] == "open":
                incident["status"] = "acked"
                valid = True
            elif kind == "escalate" and incident["status"] != "resolved":
                severity = int(event[5])
                if severity < incident["severity"]:
                    incident["severity"] = severity
                    incident["pages"] += 1
                    valid = True
            elif kind == "resolve" and incident["status"] in {"open", "acked"}:
                incident["status"] = "resolved"
                valid = True
            elif (
                kind == "reopen"
                and incident["status"] == "resolved"
                and int(event[5]) == generation + 1
            ):
                incident["generation"] = int(event[5])
                incident["severity"] = int(event[6])
                incident["owner"] = str(event[7])
                incident["status"] = "open"
                incident["pages"] += 1
                valid = True
            elif kind == "merge" and incident["status"] != "resolved":
                target = incidents.get(int(event[5]))
                if (
                    target is not None
                    and target["status"] != "resolved"
                    and int(event[5]) != incident_id
                ):
                    target["pages"] += incident["pages"]
                    incident["status"] = "merged"
                    merged += 1
                    valid = True
        if valid:
            accepted_ids.add(event_id)

    counts = {
        status: sum(incident["status"] == status for incident in incidents.values())
        for status in ["open", "acked", "resolved", "merged"]
    }
    severity = sum(
        incident["severity"]
        for incident in incidents.values()
        if incident["status"] != "merged"
    )
    pages = sum(incident["pages"] for incident in incidents.values())
    return (
        f"epoch={epoch};open={counts['open']};acked={counts['acked']};"
        f"resolved={counts['resolved']};merged={counts['merged']};"
        f"severity={severity};pages={pages};accepted={len(accepted_ids)}"
    )


def incident_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[Any, ...]] = []
    ids: list[str] = []
    epoch = 1
    next_id = 1
    for _ in range(600):
        if rng.random() < 0.05:
            epoch += rng.choice([1, 1, 2])
            events.append(("epoch", epoch))
            continue
        event_id = rng.choice(ids) if ids and rng.random() < 0.16 else f"i{next_id:03d}"
        if event_id == f"i{next_id:03d}":
            ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, -1, 1])
        incident_id = rng.randint(1, 40)
        generation = rng.randint(1, 12)
        kind = rng.choices(
            ["open", "ack", "escalate", "resolve", "reopen", "merge"],
            [0.24, 0.15, 0.16, 0.16, 0.14, 0.15],
        )[0]
        if kind == "open":
            event = (
                kind,
                event_epoch,
                event_id,
                incident_id,
                generation,
                rng.randint(1, 4),
                rng.choice(list("ABCD")),
            )
        elif kind == "escalate":
            event = (
                kind,
                event_epoch,
                event_id,
                incident_id,
                generation,
                rng.randint(1, 4),
            )
        elif kind == "reopen":
            event = (
                kind,
                event_epoch,
                event_id,
                incident_id,
                generation,
                generation + 1,
                rng.randint(1, 4),
                rng.choice(list("ABCD")),
            )
        elif kind == "merge":
            event = (
                kind,
                event_epoch,
                event_id,
                incident_id,
                generation,
                rng.randint(1, 40),
            )
        else:
            event = (kind, event_epoch, event_id, incident_id, generation)
        events.append(event)
    lines = [
        "Start: epoch=1",
        *[
            f"{event[0]}({','.join(str(value) for value in event[1:])})"
            for event in events
        ],
    ]
    return "\n".join(lines), incident_result(events)


def twopc_result(balances: dict[str, int], events: list[tuple[Any, ...]]) -> str:
    epoch = 1
    accepted_ids: set[str] = set()
    transactions: dict[str, dict[str, Any]] = {}
    counts = {"committed": 0, "aborted": 0, "fenced": 0}

    for event in events:
        kind = event[0]
        if kind == "epoch":
            new_epoch = int(event[1])
            if new_epoch > epoch:
                epoch = new_epoch
                for transaction in transactions.values():
                    if transaction["state"] == "pending":
                        transaction["state"] = "fenced"
                        counts["fenced"] += 1
            continue
        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted_ids:
            continue
        valid = False
        if kind == "begin":
            transaction_id = str(event[3])
            source = str(event[4])
            target = str(event[5])
            amount = int(event[6])
            locked = sum(
                transaction["amount"]
                for transaction in transactions.values()
                if transaction["state"] == "pending" and transaction["source"] == source
            )
            if (
                transaction_id not in transactions
                and source != target
                and balances[source] - locked >= amount
            ):
                transactions[transaction_id] = {
                    "source": source,
                    "target": target,
                    "amount": amount,
                    "prepared": set(),
                    "state": "pending",
                    "epoch": epoch,
                }
                valid = True
        else:
            transaction_id = str(event[3])
            transaction = transactions.get(transaction_id)
            if (
                transaction is None
                or transaction["state"] != "pending"
                or transaction["epoch"] != epoch
            ):
                continue
            if kind == "prepare":
                participant = str(event[4])
                if (
                    participant
                    in {
                        transaction["source"],
                        transaction["target"],
                    }
                    and participant not in transaction["prepared"]
                ):
                    transaction["prepared"].add(participant)
                    valid = True
            elif kind == "decide":
                decision = str(event[4])
                if decision == "abort":
                    transaction["state"] = "aborted"
                    counts["aborted"] += 1
                    valid = True
                elif transaction["prepared"] == {
                    transaction["source"],
                    transaction["target"],
                }:
                    balances[transaction["source"]] -= transaction["amount"]
                    balances[transaction["target"]] += transaction["amount"]
                    transaction["state"] = "committed"
                    counts["committed"] += 1
                    valid = True
            elif kind == "timeout":
                transaction["state"] = "aborted"
                counts["aborted"] += 1
                valid = True
        if valid:
            accepted_ids.add(event_id)

    pending = sum(
        transaction["state"] == "pending" for transaction in transactions.values()
    )
    return (
        ";".join(f"{account}={balances[account]}" for account in sorted(balances))
        + f";epoch={epoch};committed={counts['committed']};"
        f"aborted={counts['aborted']};fenced={counts['fenced']};"
        f"pending={pending};accepted={len(accepted_ids)}"
    )


def twopc_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    accounts = list("ABCDEF")
    balances = {account: rng.randrange(300, 701, 10) for account in accounts}
    events: list[tuple[Any, ...]] = []
    ids: list[str] = []
    tx_ids: list[str] = []
    epoch = 1
    next_id = 1
    next_tx = 1
    for _ in range(600):
        if rng.random() < 0.05:
            epoch += rng.choice([1, 1, 2])
            events.append(("epoch", epoch))
            continue
        event_id = rng.choice(ids) if ids and rng.random() < 0.16 else f"p{next_id:03d}"
        if event_id == f"p{next_id:03d}":
            ids.append(event_id)
            next_id += 1
        event_epoch = epoch + rng.choice([0, 0, 0, -1, 1])
        kind = rng.choices(
            ["begin", "prepare", "decide", "timeout"],
            [0.3, 0.28, 0.27, 0.15],
        )[0]
        if kind == "begin":
            transaction_id = f"T{next_tx:03d}"
            tx_ids.append(transaction_id)
            next_tx += 1
            source, target = rng.sample(accounts, 2)
            events.append(
                (
                    kind,
                    event_epoch,
                    event_id,
                    transaction_id,
                    source,
                    target,
                    rng.randrange(10, 151, 10),
                )
            )
        else:
            transaction_id = (
                rng.choice(tx_ids) if tx_ids else f"T{rng.randint(1, 5):03d}"
            )
            if kind == "prepare":
                events.append(
                    (
                        kind,
                        event_epoch,
                        event_id,
                        transaction_id,
                        rng.choice(accounts),
                    )
                )
            elif kind == "decide":
                events.append(
                    (
                        kind,
                        event_epoch,
                        event_id,
                        transaction_id,
                        rng.choice(["commit", "commit", "abort"]),
                    )
                )
            else:
                events.append((kind, event_epoch, event_id, transaction_id))
    lines = [
        "Start: epoch=1;" + ";".join(f"{a}={balances[a]}" for a in accounts),
        *[
            f"{event[0]}({','.join(str(value) for value in event[1:])})"
            for event in events
        ],
    ]
    return "\n".join(lines), twopc_result(balances.copy(), events)


def generated_files() -> dict[Path, str]:
    cases = {
        "inventory_reservations_xxl.md": (
            "Staff XXL Inventory Reservation Reconciliation",
            "Reconcile stock reservations, expiry, fencing, and reversal histories",
            """
State starts from the listed stock, epoch 1, time 0.

- `tick(t)` advances time and expires active reservations with `expiry<time`,
  restoring stock.
- `promote(e)` raises epoch and fences older active reservations, restoring stock.
- Other operations require current epoch and an unused accepted event ID.
- `reserve(e,id,sku,qty,expiry)` requires stock and `expiry>time`, deducts stock,
  and uses its event ID as reservation ID.
- `commit`, `release`, and `reverse` target reservation IDs. Commit keeps stock
  deducted; release restores active stock; reverse restores one committed target
  once. `adjust` changes available stock only when it remains nonnegative.
- Invalid operations do not consume their event ID.

Output exactly:
`A=<n>;B=<n>;C=<n>;D=<n>;E=<n>;epoch=<n>;now=<n>;active=<n>;committed=<n>;released=<n>;expired=<n>;fenced=<n>;reversed=<n>;accepted=<n>`.
""",
            [inventory_case(30100 + index * 97) for index in range(3)],
        ),
        "cdc_undo_reconciliation_xxl.md": (
            "Staff XXL CDC Undo Reconciliation",
            "Reconcile conditional row updates, atomic swaps, tombstones, and undo",
            """
Rows are `key=value/version/state`; current epoch starts at 1.

- `promote(e)` raises epoch.
- Other events require current epoch and an unused accepted event ID.
- `set`, `delete`, and `restore` require exact expected version and valid state,
  then increment version.
- `swap` atomically swaps two active row values when both expected versions
  match, incrementing both versions.
- `undo(id,target)` succeeds once only when target was accepted and every affected
  row still exactly equals target's post-state; it restores target's pre-state.
- Invalid events do not consume IDs.

Output all rows by numeric key, comma-separated as
`key=value/version/state`, then
`;epoch=<n>;accepted=<n>;undone=<n>`.
""",
            [cdc_case(31100 + index * 101) for index in range(3)],
        ),
        "deployment_rollout_reconciliation_xxl.md": (
            "Staff XXL Deployment Rollout Reconciliation",
            "Reconcile staged versions, health, capacity, traffic, and fencing",
            """
Each service starts with listed stable version and demand, no candidate.

- `epoch(e)` raises epoch and discards all staged candidates.
- Other events require current epoch and an unused accepted ID.
- `stage` requires no candidate and a version above stable.
- `health` requires matching candidate.
- `shift` requires healthy candidate and candidate capacity at least
  `ceil(demand*traffic/100)`.
- `demand` is accepted only if current candidate capacity still supports its
  traffic. `promote` requires healthy candidate at 100%; `rollback` requires a
  candidate. Invalid events do not consume IDs.

Every invalid, stale-epoch, or duplicate-ID operation increments `rejected`;
only valid operations increment `accepted`.

Output exactly:
`A=v<n>,B=v<n>,C=v<n>,D=v<n>,E=v<n>,F=v<n>,G=v<n>,H=v<n>;epoch=<n>;candidates=<n>;traffic=<sum>;demand=<sum>;promoted=<n>;rolled_back=<n>;accepted=<n>;rejected=<n>`.
""",
            [rollout_case(32100 + index * 103) for index in range(3)],
        ),
        "incident_lifecycle_reconciliation_xxl.md": (
            "Staff XXL Incident Lifecycle Reconciliation",
            "Reconcile generations, severity, ownership, merges, and deduplication",
            """
Current epoch starts at 1. `epoch(e)` raises it. Other events require current
epoch and an unused accepted ID.

Events have these arguments: `open(epoch,id,incident,generation,severity,owner)`,
`ack(epoch,id,incident,generation)`, `escalate(epoch,id,incident,generation,severity)`,
`resolve(epoch,id,incident,generation)`,
`reopen(epoch,id,incident,generation,new_generation,severity,owner)`, and
`merge(epoch,id,source,generation,target)`.

`open` replaces an absent incident or lower generation and sets its page count to
one. Every other event is invalid unless its `generation` equals the incident's
current generation. Ack applies only to open. Escalate applies to non-resolved
incidents only when severity number gets smaller and adds one page. Resolve
applies to open/acked. Reopen requires resolved and new generation exactly
current+1, and adds one page. Merge requires two non-resolved incidents and marks
source merged while adding its pages to target. Source and target must differ.
Invalid events do not consume IDs.

Severity checksum sums current severity for every non-merged incident. Page total
sums each incident's stored page count, including merged source records.

Output exactly:
`epoch=<n>;open=<n>;acked=<n>;resolved=<n>;merged=<n>;severity=<n>;pages=<n>;accepted=<n>`.
""",
            [incident_case(33100 + index * 107) for index in range(3)],
        ),
        "two_phase_commit_reconciliation_xxl.md": (
            "Staff XXL Two-Phase Commit Reconciliation",
            "Reconcile prepared transfers, locks, decisions, retries, and fencing",
            """
Accounts start with listed balances and epoch 1. `epoch(e)` raises epoch and
fences every pending transaction.

Other events require current epoch and an unused accepted ID. `begin` requires a
new transaction ID and enough source balance after pending source locks.
`prepare` accepts each source/target participant once. `decide(commit)` requires
both participants and transfers funds; abort always aborts pending. `timeout`
aborts pending. Invalid events do not consume IDs.

`accepted` counts valid ID-bearing `begin`, `prepare`, `decide`, and `timeout`
operations only. Epoch changes never increment `accepted` and consume no ID.

Output exactly:
`A=<n>;B=<n>;C=<n>;D=<n>;E=<n>;F=<n>;epoch=<n>;committed=<n>;aborted=<n>;fenced=<n>;pending=<n>;accepted=<n>`.
""",
            [twopc_case(34100 + index * 109) for index in range(3)],
        ),
    }
    return {
        PROBLEMS
        / filename: render_problem(
            name,
            description,
            problem,
            problem_cases,
            exact=filename == "incident_lifecycle_reconciliation_xxl.md",
        )
        for filename, (name, description, problem, problem_cases) in cases.items()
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
