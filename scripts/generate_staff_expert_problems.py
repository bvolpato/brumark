#!/usr/bin/env -S uv run python
"""Generate deterministic XL staff-engineering analysis problems."""

from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import Any


ROOT = Path(__file__).parent.parent
PROBLEMS = ROOT / "problems"
GENERATED_BY = "scripts/generate_staff_expert_problems.py"
XL_WEIGHT = 30
XXL_WEIGHT = 90


def render_problem(
    *,
    name: str,
    description: str,
    problem: str,
    cases: list[tuple[str, str]],
    weight: int = XL_WEIGHT,
) -> str:
    rendered_cases = "\n".join(
        f"## case_{index}\n{input_text}\n-->\n{expected}"
        for index, (input_text, expected) in enumerate(cases, 1)
    )
    return f"""---
name: {name}
description: {description}
type: qa
weight: {weight}
metadata:
  synthetic: true
  generated_by: {GENERATED_BY}
---

# Problem

{problem.strip()}

# Test Cases

{rendered_cases}
"""


def event_window_result(events: list[tuple[int, int, str, int]]) -> str:
    max_event_time = -1
    seen: set[str] = set()
    sums: dict[int, int] = {}
    late = 0
    duplicates = 0
    for _arrival, event_time, event_id, value in events:
        max_event_time = max(max_event_time, event_time)
        watermark = max_event_time - 8
        if event_id in seen:
            duplicates += 1
            continue
        window_start = event_time // 10 * 10
        if window_start + 10 <= watermark:
            late += 1
            continue
        seen.add(event_id)
        sums[window_start] = sums.get(window_start, 0) + value
    windows = ",".join(
        f"[{start},{start + 10})={total}" for start, total in sorted(sums.items())
    )
    return f"{windows};late={late};duplicates={duplicates}"


def event_window_case(seed: int, event_count: int = 60) -> tuple[str, str]:
    rng = random.Random(seed)
    events: list[tuple[int, int, str, int]] = []
    accepted_ids: list[str] = []
    next_id = 1
    event_clock = 0
    for arrival in range(1, event_count + 1):
        event_clock += rng.choice([0, 1, 2, 3])
        if accepted_ids and rng.random() < 0.18:
            event_id = rng.choice(accepted_ids)
        else:
            event_id = f"e{next_id:02d}"
            accepted_ids.append(event_id)
            next_id += 1
        event_time = max(0, event_clock + rng.randint(-14, 5))
        value = rng.randint(-9, 20)
        events.append((arrival, event_time, event_id, value))
    rows = [
        "| Arrival | Event time | ID | Value |",
        "|---:|---:|---|---:|",
        *[
            f"| {arrival} | {event_time} | {event_id} | {value} |"
            for arrival, event_time, event_id, value in events
        ],
    ]
    return "\n".join(rows), event_window_result(events)


def render_event_windows() -> str:
    return render_problem(
        name="Staff XL Event-Time Window Reconciliation",
        description="Reconcile out-of-order, late, and duplicate stream events",
        problem="""
Process rows in arrival order. Tumbling event-time windows are 10 minutes:
`[0,10)`, `[10,20)`, and so on.

For each row, first update `max_event_time`, then set
`watermark=max_event_time-8`. If its ID was previously accepted, count it as a
duplicate and ignore it. Otherwise, if its window end is less than or equal to
the watermark, count it late and ignore it without consuming the ID. Otherwise
accept it, consume the ID, and add its value to that window.

Output every nonempty window in ascending order as
`[start,end)=sum`, comma-separated, then `;late=<n>;duplicates=<n>`.
""",
        cases=[event_window_case(11100 + index * 43) for index in range(5)],
    )


def mvcc_replay(operations: list[tuple[str, str, str | None, int | None]]) -> str:
    keys = ["A", "B", "C", "D"]
    versions = {key: [(0, (index + 1) * 10)] for index, key in enumerate(keys)}
    commit_sequence = 0
    transactions: dict[str, dict[str, Any]] = {}
    committed: list[str] = []
    aborted: list[str] = []

    for action, transaction_id, key, value in operations:
        if action == "begin":
            transactions[transaction_id] = {
                "snapshot": commit_sequence,
                "writes": {},
            }
        elif action == "read":
            transaction = transactions[transaction_id]
            if key in transaction["writes"]:
                _ = transaction["writes"][key]
            else:
                _ = max(
                    item
                    for item in versions[str(key)]
                    if item[0] <= transaction["snapshot"]
                )[1]
        elif action == "write":
            transactions[transaction_id]["writes"][str(key)] = int(value)
        else:
            transaction = transactions[transaction_id]
            conflict = any(
                versions[write_key][-1][0] > transaction["snapshot"]
                for write_key in transaction["writes"]
            )
            if conflict:
                aborted.append(transaction_id)
                continue
            commit_sequence += 1
            for write_key, write_value in transaction["writes"].items():
                versions[write_key].append((commit_sequence, write_value))
            committed.append(transaction_id)

    values = ";".join(f"{key}={versions[key][-1][1]}" for key in keys)
    return (
        f"{values};committed={','.join(committed) or '-'};"
        f"aborted={','.join(aborted) or '-'}"
    )


def mvcc_case(
    seed: int,
    transaction_count: int = 8,
    action_range: tuple[int, int] = (4, 7),
) -> tuple[str, str]:
    rng = random.Random(seed)
    width = 1 if transaction_count < 10 else len(str(transaction_count))
    transaction_ids = [
        f"T{index:0{width}d}" for index in range(1, transaction_count + 1)
    ]
    transaction_actions: dict[str, list[tuple[str, str, str | None, int | None]]] = {}
    for transaction_id in transaction_ids:
        actions: list[tuple[str, str, str | None, int | None]] = [
            ("begin", transaction_id, None, None)
        ]
        write_count = 0
        for _ in range(rng.randint(*action_range)):
            key = rng.choice(["A", "B", "C", "D"])
            if rng.random() < 0.58:
                actions.append(("write", transaction_id, key, rng.randrange(5, 101, 5)))
                write_count += 1
            else:
                actions.append(("read", transaction_id, key, None))
        if write_count == 0:
            actions.insert(
                -1,
                ("write", transaction_id, rng.choice(["A", "B", "C", "D"]), 55),
            )
        actions.append(("commit", transaction_id, None, None))
        transaction_actions[transaction_id] = actions

    operations = []
    positions = {transaction_id: 0 for transaction_id in transaction_ids}
    while len(operations) < sum(
        len(actions) for actions in transaction_actions.values()
    ):
        candidates = [
            transaction_id
            for transaction_id in transaction_ids
            if positions[transaction_id] < len(transaction_actions[transaction_id])
        ]
        transaction_id = rng.choice(candidates)
        position = positions[transaction_id]
        operations.append(transaction_actions[transaction_id][position])
        positions[transaction_id] += 1

    lines = []
    for action, transaction_id, key, value in operations:
        if action in {"begin", "commit"}:
            lines.append(f"{action}({transaction_id})")
        elif action == "read":
            lines.append(f"read({transaction_id},{key})")
        else:
            lines.append(f"write({transaction_id},{key},{value})")
    return "```\n" + "\n".join(lines) + "\n```", mvcc_replay(operations)


def render_mvcc() -> str:
    return render_problem(
        name="Staff XL Snapshot-Isolation Replay",
        description="Replay interleaved MVCC transactions with write conflicts",
        problem="""
Initial committed values are `A=10;B=20;C=30;D=40`, all at sequence 0.

- `begin(T)` captures the current commit sequence as T's snapshot.
- Reads see T's own buffered write first, otherwise the newest committed version
  at or before T's snapshot.
- Writes remain buffered.
- At `commit(T)`, abort T if any key it wrote has a committed version newer than
  T's snapshot. Otherwise increment global commit sequence once and commit all
  T's writes at that sequence.

Output final values, then transaction IDs in actual commit-attempt order:
`A=<n>;B=<n>;C=<n>;D=<n>;committed=<ids or ->;aborted=<ids or ->`.
""",
        cases=[mvcc_case(12100 + index * 47) for index in range(5)],
    )


def ci_result(
    jobs: list[tuple[str, list[str], set[str], str, bool, bool]],
    changed: set[str],
) -> str:
    statuses: dict[str, str] = {}
    ran = []
    blocked = []
    for name, needs, condition, outcome, optional, _required in jobs:
        eligible = "*" in condition or bool(condition & changed)
        if not eligible:
            statuses[name] = "skipped"
            continue
        dependency_failed = any(
            statuses.get(need) not in {"success", "optional-failure"} for need in needs
        )
        if dependency_failed:
            statuses[name] = "blocked"
            blocked.append(name)
            continue
        ran.append(name)
        statuses[name] = (
            "optional-failure" if outcome == "failure" and optional else outcome
        )
    merge = all(
        statuses[name] == "success"
        for name, _needs, condition, _outcome, _optional, required in jobs
        if required and ("*" in condition or bool(condition & changed))
    )
    return (
        f"ran={','.join(ran) or '-'};blocked={','.join(blocked) or '-'};"
        f"merge={'yes' if merge else 'no'}"
    )


def ci_case(seed: int, job_count: int = 35) -> tuple[str, str]:
    rng = random.Random(seed)
    components = ["api", "db", "docs", "frontend", "infra", "worker"]
    changed = set(rng.sample(components, rng.randint(1, 3)))
    jobs = []
    width = max(2, len(str(job_count)))
    names = [f"J{index:0{width}d}" for index in range(1, job_count + 1)]
    for index, name in enumerate(names):
        prior = names[:index]
        need_count = min(len(prior), rng.choice([0, 0, 1, 1, 2, 3]))
        needs = sorted(rng.sample(prior, need_count)) if need_count else []
        condition = (
            {"*"}
            if rng.random() < 0.25
            else set(rng.sample(components, rng.randint(1, 2)))
        )
        outcome = "failure" if rng.random() < 0.18 else "success"
        optional = rng.random() < 0.18
        required = rng.random() < 0.3
        jobs.append((name, needs, condition, outcome, optional, required))
    rows = [
        f"Changed components: {','.join(sorted(changed))}",
        "",
        "| Job | Needs | Runs for | Outcome | Optional | Required |",
        "|---|---|---|---|---|---|",
        *[
            f"| {name} | {','.join(needs) or '-'} | "
            f"{','.join(sorted(condition))} | {outcome} | "
            f"{'yes' if optional else 'no'} | {'yes' if required else 'no'} |"
            for name, needs, condition, outcome, optional, required in jobs
        ],
    ]
    return "\n".join(rows), ci_result(jobs, changed)


def render_ci() -> str:
    return render_problem(
        name="Staff XL Conditional CI DAG Resolution",
        description="Resolve path filters, dependency blocking, optional jobs, and merge gates",
        problem="""
Process jobs in listed order; dependencies always name earlier jobs.

- A job is eligible when `Runs for` contains `*` or any changed component.
- An eligible job runs only if every need ran with effective success.
- An optional failed job has effective status `optional-failure`, which satisfies
  dependents. Any skipped, blocked, or ordinary failed need blocks the job.
- Ineligible required jobs are neutral. Merge is allowed only when every
  eligible required job ran with ordinary `success`; optional does not excuse a
  required job's own failure.

Output all jobs that ran and all blocked jobs in listed order:
`ran=<ids or ->;blocked=<ids or ->;merge=<yes|no>`.
""",
        cases=[ci_case(13100 + index * 53) for index in range(5)],
    )


def plan_tree_case(seed: int, count: int = 24) -> tuple[str, str]:
    rng = random.Random(seed)
    parents: dict[int, int | None] = {1: None}
    children: dict[int, list[int]] = {index: [] for index in range(1, count + 1)}
    for index in range(2, count + 1):
        parent = rng.randint(1, index - 1)
        parents[index] = parent
        children[parent].append(index)

    loops = {index: rng.choice([1, 1, 2, 4, 10, 25]) for index in parents}
    rows_per_loop = {index: rng.choice([1, 5, 20, 100, 500, 2000]) for index in parents}
    width = {index: rng.choice([16, 32, 64, 128, 256]) for index in parents}
    spill = {index: rng.choice([0, 0, 0, 4, 16, 64]) for index in parents}
    exclusive = {index: rng.randint(3, 90) * loops[index] for index in parents}
    inclusive: dict[int, int] = {}
    for index in range(count, 0, -1):
        inclusive[index] = exclusive[index] + sum(
            inclusive[child] for child in children[index]
        )

    top_exclusive = sorted(parents, key=lambda item: (-exclusive[item], item))[:3]
    total_bytes = sum(
        rows_per_loop[index] * loops[index] * width[index] for index in parents
    )
    total_spill = sum(spill[index] * loops[index] for index in parents)
    rows = [
        "| Node | Parent | Inclusive total ms | Actual rows/loop | Loops | Width B | Spill MB/loop |",
        "|---|---|---:|---:|---:|---:|---:|",
        *[
            f"| N{index:02d} | "
            f"{'-' if parents[index] is None else f'N{parents[index]:02d}'} | "
            f"{inclusive[index]} | {rows_per_loop[index]} | {loops[index]} | "
            f"{width[index]} | {spill[index]} |"
            for index in range(1, count + 1)
        ],
    ]
    return (
        "\n".join(rows),
        f"exclusive={','.join(f'N{index:02d}' for index in top_exclusive)};"
        f"bytes={total_bytes};spill={total_spill}MB",
    )


def render_plan_trees() -> str:
    return render_problem(
        name="Staff XL Query Plan Tree Accounting",
        description="Recover exclusive operator time and aggregate repeated work",
        problem="""
`Inclusive total ms` already includes all descendants across all loops.
Exclusive time for a node is its inclusive total minus inclusive totals of its
direct children. Work bytes are `actual rows/loop * loops * width`, summed over
all nodes. Spill is `spill MB/loop * loops`, summed over all nodes.

Output the three nodes with greatest exclusive time, descending and breaking
ties by lower node number, then totals:
`exclusive=N##,N##,N##;bytes=<n>;spill=<n>MB`.
""",
        cases=[plan_tree_case(14100 + index * 59) for index in range(5)],
    )


def format_sql_rows(rows: list[tuple[Any, ...]]) -> str:
    return (
        ";".join(
            "|".join("NULL" if value is None else str(value) for value in row)
            for row in rows
        )
        or "(no rows)"
    )


def execute_sql(
    tables: dict[str, tuple[list[str], list[tuple[Any, ...]]]], query: str
) -> str:
    connection = sqlite3.connect(":memory:")
    try:
        for name, (columns, rows) in tables.items():
            definitions = []
            for position, column in enumerate(columns):
                values = [row[position] for row in rows if row[position] is not None]
                column_type = (
                    "INTEGER" if values and isinstance(values[0], int) else "TEXT"
                )
                definitions.append(f"{column} {column_type}")
            connection.execute(f"CREATE TABLE {name} ({', '.join(definitions)})")
            placeholders = ",".join("?" for _ in columns)
            connection.executemany(
                f"INSERT INTO {name} VALUES ({placeholders})",
                rows,
            )
        result = connection.execute(query).fetchall()
    finally:
        connection.close()
    return format_sql_rows(result)


def render_sql_input(
    tables: dict[str, tuple[list[str], list[tuple[Any, ...]]]], query: str
) -> str:
    sections = []
    for name, (columns, rows) in tables.items():
        sections.extend(
            [
                f"Table `{name}`:",
                "| " + " | ".join(columns) + " |",
                "|" + "|".join("---" for _ in columns) + "|",
                *[
                    "| "
                    + " | ".join(
                        "NULL" if value is None else str(value) for value in row
                    )
                    + " |"
                    for row in rows
                ],
                "",
            ]
        )
    sections.extend(["Query:", query])
    return "\n".join(sections)


def sql_cases() -> list[tuple[str, str]]:
    rng = random.Random(15101)
    cases = []

    events = [
        (
            rng.choice(["a", "b", "c", "d"]),
            index * 3 + rng.randint(0, 2),
            rng.randint(1, 9),
        )
        for index in range(48)
    ]
    query = """WITH ordered AS (
  SELECT user, ts, value,
         CASE WHEN ts - LAG(ts) OVER (PARTITION BY user ORDER BY ts) > 7
              THEN 1 ELSE 0 END AS new_session
  FROM events
), labeled AS (
  SELECT user, ts, value,
         SUM(new_session) OVER (
           PARTITION BY user ORDER BY ts ROWS UNBOUNDED PRECEDING
         ) AS session_id
  FROM ordered
)
SELECT user, session_id, COUNT(*), SUM(value)
FROM labeled
GROUP BY user, session_id
HAVING COUNT(*) >= 2
ORDER BY user, session_id"""
    tables = {"events": (["user", "ts", "value"], events)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    edges = set()
    while len(edges) < 50:
        source = rng.randint(1, 18)
        target = rng.randint(source + 1, 20) if source < 20 else 20
        if source != target:
            edges.add((f"N{source:02d}", f"N{target:02d}"))
    edge_rows = sorted(edges)
    query = """WITH RECURSIVE reach(node) AS (
  VALUES('N01')
  UNION
  SELECT e.dst FROM edges e JOIN reach r ON e.src = r.node
)
SELECT COUNT(*), MIN(node), MAX(node) FROM reach"""
    tables = {"edges": (["src", "dst"], edge_rows)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    ledger = [
        (rng.choice(["A", "B", "C", "D", "E"]), index, rng.randint(-20, 30))
        for index in range(1, 61)
    ]
    query = """WITH balances AS (
  SELECT sku, seq,
         SUM(delta) OVER (
           PARTITION BY sku ORDER BY seq ROWS UNBOUNDED PRECEDING
         ) AS balance
  FROM ledger
), ranked AS (
  SELECT sku, balance,
         ROW_NUMBER() OVER (PARTITION BY sku ORDER BY seq DESC) AS latest
  FROM balances
)
SELECT sku, MIN(balance), MAX(CASE WHEN latest = 1 THEN balance END)
FROM ranked GROUP BY sku ORDER BY sku"""
    tables = {"ledger": (["sku", "seq", "delta"], ledger)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    users = [
        (index, rng.choice(["free", "pro", "team"]), rng.randint(1, 4))
        for index in range(1, 41)
    ]
    actions = [
        (rng.randint(1, 40), rng.randint(1, 6), rng.choice(["login", "use", "pay"]))
        for _ in range(90)
    ]
    query = """SELECT u.plan,
COUNT(DISTINCT u.id),
COUNT(DISTINCT CASE WHEN a.week BETWEEN u.signup_week AND u.signup_week + 1
                    THEN u.id END),
COUNT(DISTINCT CASE WHEN a.action = 'pay' THEN u.id END)
FROM users u LEFT JOIN actions a ON a.user_id = u.id
GROUP BY u.plan ORDER BY u.plan"""
    tables = {
        "users": (["id", "plan", "signup_week"], users),
        "actions": (["user_id", "week", "action"], actions),
    }
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    health = [
        (
            rng.choice(["api", "db", "worker"]),
            minute,
            "bad" if rng.random() < 0.38 else "ok",
        )
        for minute in range(40)
        for _ in range(1)
    ]
    query = """WITH flags AS (
  SELECT service, minute, status,
         CASE WHEN status = LAG(status) OVER (
           PARTITION BY service ORDER BY minute
         ) THEN 0 ELSE 1 END AS changed
  FROM health
), islands AS (
  SELECT service, minute, status,
         SUM(changed) OVER (
           PARTITION BY service ORDER BY minute ROWS UNBOUNDED PRECEDING
         ) AS grp
  FROM flags
), runs AS (
  SELECT service, grp, COUNT(*) AS length
  FROM islands WHERE status = 'bad'
  GROUP BY service, grp
)
SELECT service, MAX(length) FROM runs GROUP BY service ORDER BY service"""
    tables = {"health": (["service", "minute", "status"], health)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    return cases


def render_sql() -> str:
    return render_problem(
        name="Staff XL SQL Execution Semantics",
        description="Execute complex window, recursive, and cohort SQL over large tables",
        problem="""
Assume SQLite 3 semantics. Evaluate each query exactly in explicit order.
Format each row by joining columns with `|`, then join rows with `;`. Use `NULL`
for SQL NULL and `(no rows)` for an empty result. Output no explanation.
""",
        cases=sql_cases(),
    )


def incident_xl_case(seed: int, cohort_count: int = 30) -> tuple[str, str]:
    rng = random.Random(seed)
    rows = []
    before_requests_total = 0
    after_requests_total = 0
    before_errors_total = 0
    after_errors_total = 0
    width = max(2, len(str(cohort_count)))
    for index in range(1, cohort_count + 1):
        denominator = rng.choice([1, 2, 4, 5])
        sample = 1 / denominator
        before_requests = rng.randrange(30_000, 250_001, 5_000)
        after_requests = rng.randrange(30_000, 250_001, 5_000)
        before_errors = rng.randrange(denominator * 10, denominator * 501, denominator)
        after_errors = max(
            denominator,
            before_errors
            + rng.randrange(-denominator * 100, denominator * 201, denominator),
        )
        rows.append(
            (
                f"C{index:0{width}d}",
                before_requests,
                after_requests,
                before_errors // denominator,
                after_errors // denominator,
                sample,
                after_errors - before_errors,
            )
        )
        before_requests_total += before_requests
        after_requests_total += after_requests
        before_errors_total += before_errors
        after_errors_total += after_errors
    delta = (
        after_errors_total / after_requests_total
        - before_errors_total / before_requests_total
    ) * 100
    top = sorted(rows, key=lambda row: (-row[6], row[0]))[:3]
    table = [
        "| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Sample rate |",
        "|---|---:|---:|---:|---:|---:|",
        *[
            f"| {name} | {before_requests} | {after_requests} | "
            f"{observed_before} | {observed_after} | {sample:g} |"
            for (
                name,
                before_requests,
                after_requests,
                observed_before,
                observed_after,
                sample,
                _added,
            ) in rows
        ],
    ]
    return (
        "\n".join(table),
        f"before={before_errors_total};after={after_errors_total};"
        f"delta={delta:+.4f}pp;top={','.join(row[0] for row in top)}",
    )


def render_incident_xl() -> str:
    return render_problem(
        name="Staff XL Sampled Cohort Reconciliation",
        description="Aggregate and attribute sampled errors across large cohort tables",
        problem="""
Requests are full traffic. Divide observed errors by sample rate to recover true
errors. Sum true before and after errors, compute aggregate after rate minus
before rate in percentage points, and select the three cohorts with largest
increase in true error count, descending with cohort-name tie break.

Output
`before=<n>;after=<n>;delta=<signed value to 4 decimals>pp;top=C##,C##,C##`.
""",
        cases=[incident_xl_case(16100 + index * 61) for index in range(5)],
    )


def render_event_windows_xxl() -> str:
    return render_problem(
        name="Staff XXL Event-Time Window Reconciliation",
        description="Reconcile very large out-of-order and duplicate event streams",
        problem="""
Process rows in arrival order. Tumbling event-time windows are 10 minutes:
`[0,10)`, `[10,20)`, and so on.

For each row, first update `max_event_time`, then set
`watermark=max_event_time-8`. If its ID was previously accepted, count it as a
duplicate and ignore it. Otherwise, if its window end is less than or equal to
the watermark, count it late and ignore it without consuming the ID. Otherwise
accept it, consume the ID, and add its value to that window.

Output every nonempty window in ascending order as
`[start,end)=sum`, comma-separated, then `;late=<n>;duplicates=<n>`.
""",
        cases=[
            event_window_case(17100 + index * 67, event_count=180) for index in range(3)
        ],
        weight=XXL_WEIGHT,
    )


def render_mvcc_xxl() -> str:
    return render_problem(
        name="Staff XXL Snapshot-Isolation Replay",
        description="Replay large interleaved MVCC histories with write conflicts",
        problem="""
Initial committed values are `A=10;B=20;C=30;D=40`, all at sequence 0.

- `begin(T)` captures the current commit sequence as T's snapshot.
- Reads see T's own buffered write first, otherwise the newest committed version
  at or before T's snapshot.
- Writes remain buffered.
- At `commit(T)`, abort T if any key it wrote has a committed version newer than
  T's snapshot. Otherwise increment global commit sequence once and commit all
  T's writes at that sequence.

Output final values, then transaction IDs in actual commit-attempt order:
`A=<n>;B=<n>;C=<n>;D=<n>;committed=<ids or ->;aborted=<ids or ->`.
""",
        cases=[
            mvcc_case(
                18100 + index * 71,
                transaction_count=20,
                action_range=(8, 12),
            )
            for index in range(3)
        ],
        weight=XL_WEIGHT,
    )


def render_ci_xxl() -> str:
    return render_problem(
        name="Staff XXL Conditional CI DAG Resolution",
        description="Resolve large path-filtered CI graphs and merge gates",
        problem="""
Process jobs in listed order; dependencies always name earlier jobs.

- A job is eligible when `Runs for` contains `*` or any changed component.
- An eligible job runs only if every need ran with effective success.
- An optional failed job has effective status `optional-failure`, which satisfies
  dependents. Any skipped, blocked, or ordinary failed need blocks the job.
- Ineligible required jobs are neutral. Merge is allowed only when every
  eligible required job ran with ordinary `success`; optional does not excuse a
  required job's own failure.

Output all jobs that ran and all blocked jobs in listed order:
`ran=<ids or ->;blocked=<ids or ->;merge=<yes|no>`.
""",
        cases=[ci_case(19100 + index * 73, job_count=100) for index in range(3)],
        weight=XL_WEIGHT,
    )


def render_plan_trees_xxl() -> str:
    return render_problem(
        name="Staff XXL Query Plan Tree Accounting",
        description="Recover exclusive time and repeated work from very large plans",
        problem="""
`Inclusive total ms` already includes all descendants across all loops.
Exclusive time for a node is its inclusive total minus inclusive totals of its
direct children. Work bytes are `actual rows/loop * loops * width`, summed over
all nodes. Spill is `spill MB/loop * loops`, summed over all nodes.

Output the three nodes with greatest exclusive time, descending and breaking
ties by lower node number, then totals:
`exclusive=N##,N##,N##;bytes=<n>;spill=<n>MB`.
""",
        cases=[plan_tree_case(20100 + index * 79, count=72) for index in range(3)],
        weight=XL_WEIGHT,
    )


def sql_xxl_cases() -> list[tuple[str, str]]:
    rng = random.Random(21101)
    cases = []

    events = [
        (
            rng.choice(list("abcdefgh")),
            index * 2 + rng.randint(0, 2),
            rng.randint(1, 20),
        )
        for index in range(180)
    ]
    query = """WITH ordered AS (
  SELECT user, ts, value,
         CASE WHEN ts - LAG(ts) OVER (PARTITION BY user ORDER BY ts) > 9
              THEN 1 ELSE 0 END AS new_session
  FROM events
), labeled AS (
  SELECT user, ts, value,
         SUM(new_session) OVER (
           PARTITION BY user ORDER BY ts ROWS UNBOUNDED PRECEDING
         ) AS session_id
  FROM ordered
)
SELECT user, session_id, COUNT(*), SUM(value), MAX(ts) - MIN(ts)
FROM labeled
GROUP BY user, session_id
HAVING COUNT(*) >= 3
ORDER BY user, session_id"""
    tables = {"events": (["user", "ts", "value"], events)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    edges = set()
    while len(edges) < 180:
        source = rng.randint(1, 58)
        target = rng.randint(source + 1, 60)
        edges.add((f"N{source:02d}", f"N{target:02d}"))
    edge_rows = sorted(edges)
    query = """WITH RECURSIVE reach(node) AS (
  VALUES('N01')
  UNION
  SELECT e.dst FROM edges e JOIN reach r ON e.src = r.node
)
SELECT COUNT(*), MIN(node), MAX(node) FROM reach"""
    tables = {"edges": (["src", "dst"], edge_rows)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    ledger = [
        (
            f"S{rng.randint(1, 12):02d}",
            index,
            rng.randint(-40, 60),
        )
        for index in range(1, 221)
    ]
    query = """WITH balances AS (
  SELECT sku, seq,
         SUM(delta) OVER (
           PARTITION BY sku ORDER BY seq ROWS UNBOUNDED PRECEDING
         ) AS balance
  FROM ledger
), ranked AS (
  SELECT sku, balance,
         ROW_NUMBER() OVER (PARTITION BY sku ORDER BY seq DESC) AS latest
  FROM balances
)
SELECT sku, MIN(balance), MAX(balance),
       MAX(CASE WHEN latest = 1 THEN balance END)
FROM ranked GROUP BY sku ORDER BY sku"""
    tables = {"ledger": (["sku", "seq", "delta"], ledger)}
    cases.append((render_sql_input(tables, query), execute_sql(tables, query)))

    return cases


def render_sql_xxl() -> str:
    return render_problem(
        name="Staff XXL SQL Execution Semantics",
        description="Execute complex SQL over very large synthetic tables",
        problem="""
Assume SQLite 3 semantics. Evaluate each query exactly in explicit order.
Format each row by joining columns with `|`, then join rows with `;`. Use `NULL`
for SQL NULL and `(no rows)` for an empty result. Output no explanation.
""",
        cases=sql_xxl_cases(),
        weight=XL_WEIGHT,
    )


def render_incident_xxl() -> str:
    return render_problem(
        name="Staff XXL Sampled Cohort Reconciliation",
        description="Aggregate sampled errors across very large cohort tables",
        problem="""
Requests are full traffic. Divide observed errors by sample rate to recover true
errors. Sum true before and after errors, compute aggregate after rate minus
before rate in percentage points, and select the three cohorts with largest
increase in true error count, descending with cohort-name tie break.

Output
`before=<n>;after=<n>;delta=<signed value to 4 decimals>pp;top=C###,C###,C###`.
""",
        cases=[
            incident_xl_case(22100 + index * 83, cohort_count=100) for index in range(3)
        ],
        weight=XL_WEIGHT,
    )


def replay_queue(events: list[tuple[Any, ...]]) -> str:
    now = 0
    messages: dict[str, dict[str, Any]] = {}
    duplicates = 0
    rejected = 0

    def expire() -> None:
        for message in messages.values():
            if message["state"] == "inflight" and message["expiry"] < now:
                message["state"] = "pending"
                message["owner"] = None
                message["expiry"] = None

    for event in events:
        kind = event[0]
        if kind == "tick":
            now = max(now, int(event[1]))
            expire()
            continue
        if kind == "publish":
            _, message_id, payload = event
            if message_id in messages:
                duplicates += 1
                continue
            messages[message_id] = {
                "payload": int(payload),
                "state": "pending",
                "owner": None,
                "expiry": None,
                "attempts": 0,
            }
            continue

        message_id = str(event[2])
        message = messages.get(message_id)
        if message is None:
            rejected += 1
            continue
        if kind == "claim":
            _, worker, _message_id, lease_until = event
            if message["state"] != "pending" or int(lease_until) <= now:
                rejected += 1
                continue
            if message["attempts"] >= 3:
                message["state"] = "dead"
                rejected += 1
                continue
            message["state"] = "inflight"
            message["owner"] = worker
            message["expiry"] = int(lease_until)
            message["attempts"] += 1
            continue

        _, worker, _message_id = event
        valid_owner = (
            message["state"] == "inflight"
            and message["owner"] == worker
            and message["expiry"] >= now
        )
        if not valid_owner:
            rejected += 1
            continue
        if kind == "ack":
            message["state"] = "done"
        else:
            message["state"] = "pending"
        message["owner"] = None
        message["expiry"] = None

    expire()
    counts = {
        state: sum(message["state"] == state for message in messages.values())
        for state in ["done", "pending", "inflight", "dead"]
    }
    checksum = sum(
        message["payload"]
        for message in messages.values()
        if message["state"] == "done"
    )
    attempts = sum(message["attempts"] for message in messages.values())
    return (
        f"done={counts['done']};pending={counts['pending']};"
        f"inflight={counts['inflight']};dead={counts['dead']};"
        f"checksum={checksum};attempts={attempts};"
        f"duplicates={duplicates};rejected={rejected}"
    )


def queue_case(seed: int, event_count: int = 400) -> tuple[str, str]:
    rng = random.Random(seed)
    workers = ["A", "B", "C", "D"]
    known_ids: list[str] = []
    events: list[tuple[Any, ...]] = []
    now = 0
    next_id = 1
    for _ in range(event_count):
        choice = rng.random()
        if choice < 0.12:
            now += rng.randint(1, 4)
            events.append(("tick", now))
        elif choice < 0.32:
            if known_ids and rng.random() < 0.25:
                message_id = rng.choice(known_ids)
            else:
                message_id = f"m{next_id:03d}"
                known_ids.append(message_id)
                next_id += 1
            events.append(("publish", message_id, rng.randint(1, 99)))
        elif choice < 0.62:
            message_id = (
                rng.choice(known_ids) if known_ids else f"m{rng.randint(1, 5):03d}"
            )
            events.append(
                (
                    "claim",
                    rng.choice(workers),
                    message_id,
                    now + rng.randint(-1, 8),
                )
            )
        else:
            message_id = (
                rng.choice(known_ids) if known_ids else f"m{rng.randint(1, 5):03d}"
            )
            events.append(
                (
                    "ack" if rng.random() < 0.65 else "nack",
                    rng.choice(workers),
                    message_id,
                )
            )
    lines = [
        f"{event[0]}({','.join(str(value) for value in event[1:])})" for event in events
    ]
    return "```\n" + "\n".join(lines) + "\n```", replay_queue(events)


def render_queue_xxl() -> str:
    return render_problem(
        name="Staff XXL Queue Redelivery Reconciliation",
        description="Reconcile large lease, retry, deduplication, and dead-letter histories",
        problem="""
State starts at time 0 with an empty queue.

- `tick(t)` advances time to `max(now,t)`, then every inflight message whose
  expiry is strictly less than now returns to pending.
- `publish(id,payload)` creates a pending message. Reusing any known ID increments
  `duplicates` and changes nothing.
- `claim(worker,id,until)` requires a pending message and `until>now`. A message
  with three prior successful claims instead moves to dead and the claim is
  rejected. A valid claim increments attempts and makes it inflight.
- `ack(worker,id)` and `nack(worker,id)` require the current owner before or at
  expiry. Ack makes done; nack makes pending. Every invalid claim, ack, or nack
  increments `rejected`.

After all events, expire leases once more. Output
`done=<n>;pending=<n>;inflight=<n>;dead=<n>;checksum=<sum of done payloads>;attempts=<n>;duplicates=<n>;rejected=<n>`.
""",
        cases=[queue_case(23100 + index * 89) for index in range(3)],
        weight=XXL_WEIGHT,
    )


def generated_files() -> dict[Path, str]:
    return {
        PROBLEMS
        / "engineering_analysis"
        / "event_time_windows_xl.md": render_event_windows(),
        PROBLEMS / "engineering_analysis" / "mvcc_replay_xl.md": render_mvcc(),
        PROBLEMS / "engineering_analysis" / "ci_dag_resolution_xl.md": render_ci(),
        PROBLEMS / "query_plans" / "plan_tree_accounting_xl.md": (render_plan_trees()),
        PROBLEMS / "query_plans" / "sql_execution_semantics_xl.md": render_sql(),
        PROBLEMS
        / "engineering_analysis"
        / "sampled_cohort_reconciliation_xl.md": render_incident_xl(),
        PROBLEMS
        / "engineering_analysis"
        / "event_time_windows_xxl.md": render_event_windows_xxl(),
        PROBLEMS / "engineering_analysis" / "mvcc_replay_xxl.md": (render_mvcc_xxl()),
        PROBLEMS / "engineering_analysis" / "ci_dag_resolution_xxl.md": (
            render_ci_xxl()
        ),
        PROBLEMS / "query_plans" / "plan_tree_accounting_xxl.md": (
            render_plan_trees_xxl()
        ),
        PROBLEMS / "query_plans" / "sql_execution_semantics_xxl.md": (render_sql_xxl()),
        PROBLEMS
        / "engineering_analysis"
        / "sampled_cohort_reconciliation_xxl.md": render_incident_xxl(),
        PROBLEMS
        / "engineering_analysis"
        / "queue_redelivery_reconciliation_xxl.md": render_queue_xxl(),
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
