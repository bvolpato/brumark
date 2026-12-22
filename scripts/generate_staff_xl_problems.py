#!/usr/bin/env -S uv run python
"""Generate deterministic long-form staff engineering benchmark problems."""

from __future__ import annotations

import argparse
import heapq
import random
import string
from pathlib import Path


ROOT = Path(__file__).parent.parent
PROBLEMS = ROOT / "problems"
GENERATED_BY = "scripts/generate_staff_xl_problems.py"

LEDGER_RULES = """- State has current `epoch`, balances A/B/C, accepted operation IDs, and reversed target IDs.
- `promote(e)` sets epoch to `max(current, e)` and is not counted as applied.
- A `credit`, `transfer`, or `reverse` is accepted only when its epoch equals current epoch and its own ID was not accepted before.
- Transfers require sufficient source balance.
- A reversal target must be an accepted credit, transfer, or reversal that has not already been reversed. Apply the target's exact inverse.
- A successful reversal is itself accepted and may be targeted by a later reversal.
- Ignored operations change nothing and do not consume their ID.
- `applied` is the total accepted credits, transfers, and reversals, including successful reversals.
- `reversed` is the number of successful reversal operations."""


def ledger_case(seed: int, operation_count: int = 100) -> tuple[str, str]:
    rng = random.Random(seed)
    start_epoch = rng.randint(2, 12)
    balances = {account: rng.randrange(100, 501, 10) for account in "ABC"}
    epoch = start_epoch
    events: list[list[object]] = []
    id_pool = [f"e{index}" for index in range(1, 51)]

    for index in range(operation_count):
        if rng.random() < 0.1:
            epoch += rng.choice([1, 1, 2])
            events.append(["promote", epoch])
            continue

        event_epoch = (
            epoch if rng.random() < 0.78 else max(1, epoch - rng.choice([1, 2]))
        )
        event_id = rng.choice(id_pool) if rng.random() < 0.28 else f"x{seed}_{index}"
        kind = rng.choices(["transfer", "credit", "reverse"], [0.52, 0.25, 0.23])[0]
        if kind == "transfer":
            source, target = rng.sample(list("ABC"), 2)
            events.append(
                [
                    kind,
                    event_epoch,
                    event_id,
                    source,
                    target,
                    rng.randrange(5, 121, 5),
                ]
            )
        elif kind == "credit":
            events.append(
                [
                    kind,
                    event_epoch,
                    event_id,
                    rng.choice(list("ABC")),
                    rng.randrange(5, 81, 5),
                ]
            )
        else:
            events.append([kind, event_epoch, event_id, rng.choice(id_pool)])

    expected = replay_ledger(start_epoch, balances, events)
    lines = [
        f"Start: epoch={start_epoch}; "
        + "; ".join(f"{account}={balances[account]}" for account in "ABC")
    ]
    for event in events:
        lines.append(f"{event[0]}({','.join(str(value) for value in event[1:])})")
    return "\n".join(lines), expected


def replay_ledger(
    start_epoch: int, start_balances: dict[str, int], events: list[list[object]]
) -> str:
    epoch = start_epoch
    balances = start_balances.copy()
    accepted: dict[str, dict[str, int]] = {}
    reversed_targets: set[str] = set()

    for event in events:
        kind = str(event[0])
        if kind == "promote":
            epoch = max(epoch, int(event[1]))
            continue

        event_epoch = int(event[1])
        event_id = str(event[2])
        if event_epoch != epoch or event_id in accepted:
            continue

        if kind == "credit":
            deltas = {str(event[3]): int(event[4])}
        elif kind == "transfer":
            source = str(event[3])
            target = str(event[4])
            amount = int(event[5])
            if balances[source] < amount:
                continue
            deltas = {source: -amount, target: amount}
        elif kind == "reverse":
            target_id = str(event[3])
            if target_id not in accepted or target_id in reversed_targets:
                continue
            deltas = {account: -delta for account, delta in accepted[target_id].items()}
            reversed_targets.add(target_id)
        else:
            continue

        for account, delta in deltas.items():
            balances[account] += delta
        accepted[event_id] = deltas

    return (
        f"A={balances['A']};B={balances['B']};C={balances['C']};"
        f"epoch={epoch};applied={len(accepted)};reversed={len(reversed_targets)}"
    )


def task_names(count: int) -> list[str]:
    names = list(string.ascii_uppercase)
    suffix = 0
    while len(names) < count:
        names.append(f"A{string.ascii_uppercase[suffix]}")
        suffix += 1
    return names[:count]


def scheduler_case(
    seed: int, task_count: int = 35
) -> tuple[list[tuple[str, int, int, list[str]]], str]:
    rng = random.Random(seed)
    names = (
        task_names(task_count)
        if task_count <= 52
        else [f"T{index:03d}" for index in range(1, task_count + 1)]
    )
    tasks: dict[str, tuple[int, int, list[str]]] = {}
    for index, name in enumerate(names):
        prior = names[:index]
        dependency_count = min(len(prior), rng.choice([0, 1, 1, 2, 2, 3, 4]))
        dependencies = (
            sorted(rng.sample(prior, dependency_count)) if dependency_count else []
        )
        tasks[name] = (rng.randint(1, 12), rng.randint(1, 9), dependencies)

    finish_time, order = schedule(tasks)
    rows = [
        (name, duration, priority, dependencies)
        for name, (duration, priority, dependencies) in tasks.items()
    ]
    return rows, f"time={finish_time};order={order}"


def schedule(tasks: dict[str, tuple[int, int, list[str]]]) -> tuple[int, str]:
    now = 0
    done: set[str] = set()
    started: set[str] = set()
    running: list[tuple[int, str]] = []
    completion_order: list[str] = []

    while len(done) < len(tasks):
        ready = [
            name
            for name, (_, _, dependencies) in tasks.items()
            if name not in started and all(dep in done for dep in dependencies)
        ]
        ready.sort(key=lambda name: (-tasks[name][1], name))
        while len(running) < 2 and ready:
            name = ready.pop(0)
            started.add(name)
            heapq.heappush(running, (now + tasks[name][0], name))

        now = running[0][0]
        completed = []
        while running and running[0][0] == now:
            completed.append(heapq.heappop(running)[1])
        for name in sorted(completed):
            done.add(name)
            completion_order.append(name)

    return now, ",".join(completion_order)


def migration_case(
    seed: int, event_count: int = 100, row_count: int = 20
) -> tuple[str, str]:
    rng = random.Random(seed)
    rows = {
        row_id: {
            "source": rng.randint(2, 50),
            "derived": None,
            "version": rng.randint(0, 8),
            "deleted": False,
        }
        for row_id in range(1, row_count + 1)
    }
    for row in rows.values():
        if rng.random() < 0.45:
            row["derived"] = int(row["source"]) * 2

    events: list[list[object]] = []
    for _ in range(event_count):
        row_id = rng.randint(1, row_count)
        kind = rng.choices(
            ["user", "backfill", "delete", "restore"], [0.34, 0.36, 0.15, 0.15]
        )[0]
        if kind in {"user", "restore"}:
            events.append([kind, row_id, rng.randint(3, 60)])
        elif kind == "backfill":
            events.append([kind, row_id, rng.randint(0, 15)])
        else:
            events.append([kind, row_id])

    start = ",".join(format_migration_row(row_id, row) for row_id, row in rows.items())
    expected = replay_migration(rows, events)
    lines = [f"Start: {start}"]
    for event in events:
        lines.append(f"{event[0]}({','.join(str(value) for value in event[1:])})")
    return "\n".join(lines), expected


def replay_migration(
    start_rows: dict[int, dict[str, int | bool | None]],
    events: list[list[object]],
) -> str:
    rows = {row_id: row.copy() for row_id, row in start_rows.items()}
    for event in events:
        kind = str(event[0])
        row = rows[int(event[1])]
        if kind == "user" and not row["deleted"]:
            row["source"] = int(event[2])
            row["version"] = int(row["version"]) + 1
        elif (
            kind == "backfill"
            and not row["deleted"]
            and row["version"] == int(event[2])
        ):
            row["derived"] = int(row["source"]) * 2
            row["version"] = int(row["version"]) + 1
        elif kind == "delete" and not row["deleted"]:
            row["deleted"] = True
            row["version"] = int(row["version"]) + 1
        elif kind == "restore" and row["deleted"]:
            row["deleted"] = False
            row["source"] = int(event[2])
            row["derived"] = None
            row["version"] = int(row["version"]) + 1

    return ",".join(
        format_migration_row(row_id, row) for row_id, row in sorted(rows.items())
    )


def format_migration_row(row_id: int, row: dict[str, int | bool | None]) -> str:
    derived = "null" if row["derived"] is None else str(row["derived"])
    state = "deleted" if row["deleted"] else "active"
    return f"{row_id}={row['source']}/{derived}/{row['version']}/{state}"


def render_ledger() -> str:
    cases = []
    for index, seed in enumerate([401, 503, 607, 709, 811], 1):
        input_text, expected = ledger_case(seed)
        cases.append(f"## case_{index}\n```\n{input_text}\n```\n-->\n{expected}")
    return f"""---
name: Staff XL Fenced Ledger Replay
description: Replay long fenced, deduplicated transfer and reversal histories
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
  scoring: key_value
---

# Problem

Replay each ledger using these rules:

{LEDGER_RULES}

Output `A=<n>;B=<n>;C=<n>;epoch=<n>;applied=<n>;reversed=<n>`.

# Test Cases

{chr(10).join(cases)}
"""


def render_scheduler() -> str:
    cases = []
    for index, seed in enumerate([1201, 1303, 1409, 1511, 1601], 1):
        rows, expected = scheduler_case(seed)
        table = [
            "| Task | Duration | Priority | Dependencies |",
            "|---|---:|---:|---|",
        ]
        table.extend(
            f"| {name} | {duration} | {priority} | {','.join(deps) or '-'} |"
            for name, duration, priority, deps in rows
        )
        cases.append(f"## case_{index}\n" + "\n".join(table) + f"\n-->\n{expected}")
    return f"""---
name: Staff XL Deterministic Build Scheduler
description: Simulate large dependency-aware builds on two deterministic workers
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
---

# Problem

Simulate each build:

- Exactly two non-preemptive workers.
- A task is ready when all dependencies complete.
- Fill free workers by higher priority, then task name alphabetically.
- Simultaneous completions are recorded alphabetically before new tasks start.

Output `time=<minutes>;order=<comma-separated completion order>`.

# Test Cases

{chr(10).join(cases)}
"""


def render_migration() -> str:
    cases = []
    for index, seed in enumerate([2003, 2011, 2027, 2039, 2053], 1):
        input_text, expected = migration_case(seed)
        cases.append(f"## case_{index}\n```\n{input_text}\n```\n-->\n{expected}")
    return f"""---
name: Staff XL Online Migration Replay
description: Replay long conditional backfill and user-write histories
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
---

# Problem

Rows are `id=source/derived/version/state`.

- `user(id,new_source)` applies to active rows and increments version.
- `backfill(id,read_version)` applies only when active and version matches; it sets `derived=source*2` and increments version.
- `delete(id)` deletes an active row and increments version.
- `restore(id,new_source)` restores a deleted row, clears derived, and increments version.
- Ignored operations change nothing.

Output all rows by ID, comma-separated.

# Test Cases

{chr(10).join(cases)}
"""


def render_ledger_xxl() -> str:
    cases = []
    for index, seed in enumerate([3001, 3011, 3023], 1):
        input_text, expected = ledger_case(seed, operation_count=500)
        cases.append(f"## case_{index}\n```\n{input_text}\n```\n-->\n{expected}")
    return f"""---
name: Staff XXL Fenced Ledger Reconciliation
description: Reconcile very large fenced and deduplicated financial event streams
type: qa
weight: 90
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
  scoring: key_value
---

# Problem

Replay each ledger using these rules:

{LEDGER_RULES}

Output `A=<n>;B=<n>;C=<n>;epoch=<n>;applied=<n>;reversed=<n>`.

# Test Cases

{chr(10).join(cases)}
"""


def render_scheduler_xxl() -> str:
    cases = []
    for index, seed in enumerate([4001, 4013, 4021], 1):
        rows, expected = scheduler_case(seed, task_count=100)
        table = [
            "| Task | Duration | Priority | Dependencies |",
            "|---|---:|---:|---|",
        ]
        table.extend(
            f"| {name} | {duration} | {priority} | {','.join(deps) or '-'} |"
            for name, duration, priority, deps in rows
        )
        cases.append(f"## case_{index}\n" + "\n".join(table) + f"\n-->\n{expected}")
    return f"""---
name: Staff XXL Build Graph Scheduling
description: Simulate very large deterministic dependency graphs on two workers
type: qa
weight: 90
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
---

# Problem

Use the Staff XL scheduler rules: two non-preemptive workers, dependencies must
finish first, higher priority wins, task name breaks ties, and simultaneous
completions are recorded alphabetically.

Output `time=<minutes>;order=<comma-separated completion order>`.

# Test Cases

{chr(10).join(cases)}
"""


def render_migration_xxl() -> str:
    cases = []
    for index, seed in enumerate([5003, 5011, 5021], 1):
        input_text, expected = migration_case(seed, event_count=500, row_count=40)
        cases.append(f"## case_{index}\n```\n{input_text}\n```\n-->\n{expected}")
    return f"""---
name: Staff XXL Online Migration Reconciliation
description: Reconcile very large conditional backfill and user-write histories
type: qa
weight: 90
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
---

# Problem

Rows are `id=source/derived/version/state`.

- `user(id,new_source)` applies to active rows and increments version.
- `backfill(id,read_version)` applies only when active and version matches; it
  sets `derived=source*2` and increments version.
- `delete(id)` deletes an active row and increments version.
- `restore(id,new_source)` restores a deleted row, clears derived, and increments
  version.
- Ignored operations change nothing.

Output all rows by ID, comma-separated.

# Test Cases

{chr(10).join(cases)}
"""


def generated_files() -> dict[Path, str]:
    return {
        PROBLEMS / "engineering_analysis" / "event_replay_xl.md": render_ledger(),
        PROBLEMS / "engineering_analysis" / "build_scheduler_xl.md": render_scheduler(),
        PROBLEMS
        / "engineering_analysis"
        / "migration_replay_xl.md": render_migration(),
        PROBLEMS
        / "engineering_analysis"
        / "event_reconciliation_xxl.md": render_ledger_xxl(),
        PROBLEMS
        / "engineering_analysis"
        / "build_scheduler_xxl.md": render_scheduler_xxl(),
        PROBLEMS
        / "engineering_analysis"
        / "migration_reconciliation_xxl.md": render_migration_xxl(),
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
