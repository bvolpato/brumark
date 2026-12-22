#!/usr/bin/env -S uv run python
"""Generate deterministic hard staff-engineering benchmark problems."""

from __future__ import annotations

import argparse
import math
import random
import sqlite3
from pathlib import Path
from typing import Any


ROOT = Path(__file__).parent.parent
PROBLEMS = ROOT / "problems"
GENERATED_BY = "scripts/generate_staff_hard_problems.py"
WEIGHT = 30


def render_problem(
    *,
    name: str,
    description: str,
    problem: str,
    cases: list[tuple[str, str]],
    weight: int = WEIGHT,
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


def is_linearizable(operations: list[dict[str, Any]]) -> bool:
    predecessors = {
        operation["id"]: {
            other["id"] for other in operations if other["return"] < operation["call"]
        }
        for operation in operations
    }
    by_id = {operation["id"]: operation for operation in operations}

    def search(placed: frozenset[str], value: int) -> bool:
        if len(placed) == len(operations):
            return True
        for operation_id in sorted(by_id):
            if operation_id in placed:
                continue
            if not predecessors[operation_id] <= placed:
                continue
            operation = by_id[operation_id]
            next_value = value
            if operation["kind"] == "read":
                if operation["result"] != value:
                    continue
            else:
                next_value = operation["value"]
            if search(placed | {operation_id}, next_value):
                return True
        return False

    return search(frozenset(), 0)


def linearizability_case(seed: int, should_pass: bool) -> tuple[str, str]:
    rng = random.Random(seed)
    while True:
        operations: list[dict[str, Any]] = []
        write_value = 1
        for index in range(8):
            call = rng.randint(0, 18)
            operation = {
                "id": f"op{index + 1}",
                "call": call,
                "return": call + rng.randint(3, 10),
                "kind": "write" if index in {0, 2, 5, 7} else "read",
                "value": None,
                "result": None,
            }
            if operation["kind"] == "write":
                operation["value"] = write_value
                write_value += 1
            operations.append(operation)

        predecessors = {
            operation["id"]: {
                other["id"]
                for other in operations
                if other["return"] < operation["call"]
            }
            for operation in operations
        }
        placed: set[str] = set()
        hidden_order = []
        while len(hidden_order) < len(operations):
            ready = [
                operation
                for operation in operations
                if operation["id"] not in placed
                and predecessors[operation["id"]] <= placed
            ]
            operation = rng.choice(ready)
            hidden_order.append(operation)
            placed.add(operation["id"])

        value = 0
        reads = []
        for operation in hidden_order:
            if operation["kind"] == "write":
                value = int(operation["value"])
            else:
                operation["result"] = value
                reads.append(operation)

        if should_pass:
            break

        alternatives = [0, 1, 2, 3, 4]
        rng.shuffle(reads)
        made_invalid = False
        for read in reads:
            original = read["result"]
            for alternative in alternatives:
                if alternative == original:
                    continue
                read["result"] = alternative
                if not is_linearizable(operations):
                    made_invalid = True
                    break
            if made_invalid:
                break
            read["result"] = original
        if made_invalid:
            break

    rows = [
        "| Op | Call | Return | Operation | Result |",
        "|---|---:|---:|---|---|",
    ]
    for operation in sorted(operations, key=lambda item: (item["call"], item["id"])):
        if operation["kind"] == "write":
            action = f"write({operation['value']})"
            result = "ok"
        else:
            action = "read()"
            result = str(operation["result"])
        rows.append(
            f"| {operation['id']} | {operation['call']} | "
            f"{operation['return']} | {action} | {result} |"
        )
    expected = "linearizable" if is_linearizable(operations) else "not linearizable"
    assert (expected == "linearizable") is should_pass
    return "\n".join(rows), expected


def render_linearizability() -> str:
    cases = [
        linearizability_case(5100 + index * 17, index % 2 == 0) for index in range(12)
    ]
    return render_problem(
        name="Staff Hard Register Linearizability",
        description="Check overlapping register histories against real-time ordering",
        problem="""
A single register starts at `0`. Each operation linearizes at one instant between
its call and return. If one operation returns strictly before another is called,
the first must linearize first. A write stores its value; a read returns the
latest value in the chosen linearization.

Output exactly `linearizable` if any valid total order exists, otherwise
`not linearizable`.
""",
        cases=cases,
    )


SQL_CASES = [
    (
        {
            "users": (["id"], [(1,), (2,), (3,), (4,)]),
            "events": (
                ["user_id", "kind"],
                [(1, "ok"), (1, "bad"), (2, "ok"), (4, "bad")],
            ),
        },
        """SELECT u.id, COUNT(e.kind)
FROM users u LEFT JOIN events e ON e.user_id = u.id
WHERE e.kind <> 'bad'
GROUP BY u.id ORDER BY u.id""",
    ),
    (
        {
            "users": (["id"], [(1,), (2,), (3,), (4,)]),
            "events": (
                ["user_id", "kind"],
                [(1, "ok"), (1, "bad"), (2, "ok"), (4, "bad")],
            ),
        },
        """SELECT u.id, COUNT(e.kind)
FROM users u LEFT JOIN events e
  ON e.user_id = u.id AND e.kind <> 'bad'
GROUP BY u.id ORDER BY u.id""",
    ),
    (
        {
            "a": (["x"], [(1,), (2,), (3,), (4,)]),
            "b": (
                ["x"],
                [(2,), (None,)],
            ),
        },
        "SELECT x FROM a WHERE x NOT IN (SELECT x FROM b) ORDER BY x",
    ),
    (
        {
            "a": (["x"], [(1,), (2,), (3,), (4,)]),
            "b": (
                ["x"],
                [(2,), (None,)],
            ),
        },
        """SELECT a.x FROM a
WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.x = a.x)
ORDER BY a.x""",
    ),
    (
        {
            "t": (
                ["g", "v"],
                [("a", 1), ("a", None), ("a", 3), ("b", None), ("b", 5)],
            )
        },
        """SELECT g, COUNT(*), COUNT(v), SUM(v)
FROM t GROUP BY g ORDER BY g""",
    ),
    (
        {
            "t": (
                ["id", "k", "v"],
                [(1, 1, 5), (2, 1, 7), (3, 2, 11), (4, 2, 13), (5, 3, 17)],
            )
        },
        """SELECT id, SUM(v) OVER (
  ORDER BY k ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
) FROM t ORDER BY id""",
    ),
    (
        {
            "t": (
                ["id", "k", "v"],
                [(1, 1, 5), (2, 1, 7), (3, 2, 11), (4, 2, 13), (5, 3, 17)],
            )
        },
        """SELECT id, SUM(v) OVER (
  ORDER BY k RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
) FROM t ORDER BY id""",
    ),
    (
        {
            "t": (
                ["id", "score"],
                [(1, 9), (2, 9), (3, 7), (4, 5), (5, 5)],
            )
        },
        """SELECT id,
RANK() OVER (ORDER BY score DESC),
DENSE_RANK() OVER (ORDER BY score DESC)
FROM t ORDER BY id""",
    ),
    (
        {
            "t": (
                ["x"],
                [(1,), (1,), (2,), (3,)],
            )
        },
        """SELECT x, COUNT(*) FROM (
  SELECT x FROM t UNION ALL SELECT x FROM t WHERE x >= 2
) GROUP BY x ORDER BY x""",
    ),
    (
        {
            "orders": (
                ["customer", "amount"],
                [("a", 5), ("a", 9), ("a", 9), ("b", 4), ("b", 8), ("c", 3)],
            )
        },
        """SELECT customer, amount FROM orders o
WHERE amount = (
  SELECT MAX(amount) FROM orders i WHERE i.customer = o.customer
) ORDER BY customer, amount""",
    ),
    (
        {
            "edges": (
                ["src", "dst"],
                [("a", "b"), ("a", "c"), ("b", "c"), ("c", "a"), ("c", "d")],
            )
        },
        """SELECT e1.src, COUNT(DISTINCT e2.dst)
FROM edges e1 JOIN edges e2 ON e1.dst = e2.src
WHERE e2.dst <> e1.src
GROUP BY e1.src ORDER BY e1.src""",
    ),
    (
        {
            "t": (
                ["id", "v"],
                [(1, 10), (2, None), (3, 4), (4, 10), (5, None)],
            )
        },
        """SELECT
SUM(CASE WHEN v = 10 THEN 1 ELSE 0 END),
SUM(CASE WHEN v <> 10 THEN 1 ELSE 0 END),
COUNT(v)
FROM t""",
    ),
]


def sql_output(
    tables: dict[str, tuple[list[str], list[tuple[Any, ...]]]], query: str
) -> str:
    connection = sqlite3.connect(":memory:")
    try:
        for name, (columns, rows) in tables.items():
            column_types = []
            for index, column in enumerate(columns):
                values = [row[index] for row in rows if row[index] is not None]
                kind = "INTEGER" if values and isinstance(values[0], int) else "TEXT"
                column_types.append(f"{column} {kind}")
            connection.execute(f"CREATE TABLE {name} ({', '.join(column_types)})")
            placeholders = ",".join("?" for _ in columns)
            connection.executemany(
                f"INSERT INTO {name} VALUES ({placeholders})",
                rows,
            )
        result = connection.execute(query).fetchall()
    finally:
        connection.close()
    return (
        ";".join(
            "|".join("NULL" if value is None else str(value) for value in row)
            for row in result
        )
        or "(no rows)"
    )


def render_sql_semantics() -> str:
    cases = []
    for tables, query in SQL_CASES:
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
                ]
            )
        sections.extend(["", "Query:", query])
        cases.append(("\n".join(sections), sql_output(tables, query)))
    return render_problem(
        name="Staff Hard SQL Result Semantics",
        description="Evaluate joins, NULLs, grouping, and window frames exactly",
        problem="""
Assume SQLite 3 semantics. Evaluate each query exactly in its explicit order.
Format each row by joining columns with `|`, then join rows with `;`. Use `NULL`
for SQL NULL and `(no rows)` for an empty result. Output no explanation.
""",
        cases=cases,
    )


def plan_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    nodes = []
    for index in range(1, 7):
        estimated = rng.choice([1, 5, 20, 100, 500, 2000])
        multiplier = rng.choice([0.02, 0.1, 0.5, 1, 4, 20, 100])
        actual = max(1, round(estimated * multiplier))
        loops = rng.choice([1, 1, 2, 5, 20, 100])
        width = rng.choice([16, 32, 64, 128, 256])
        spill = rng.choice([0, 0, 0, 8, 32, 96])
        nodes.append((f"N{index}", estimated, actual, loops, width, spill))
    work_node = max(nodes, key=lambda row: (row[2] * row[3] * row[4], -int(row[0][1:])))
    estimate_node = max(
        nodes,
        key=lambda row: (
            max(row[2] / row[1], row[1] / row[2]),
            -int(row[0][1:]),
        ),
    )
    total_spill = sum(row[5] * row[3] for row in nodes)
    rows = [
        "| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |",
        "|---|---:|---:|---:|---:|---:|",
        *[
            f"| {node} | {estimated} | {actual} | {loops} | {width} | {spill} |"
            for node, estimated, actual, loops, width, spill in nodes
        ],
    ]
    return (
        "\n".join(rows),
        f"work={work_node[0]};misestimate={estimate_node[0]};spill={total_spill}MB",
    )


def render_plan_accounting() -> str:
    return render_problem(
        name="Staff Hard Query Plan Accounting",
        description="Find dominant operators, cardinality errors, and repeated spills",
        problem="""
For each plan:

- operator work is `actual rows/loop * loops * width`;
- cardinality error is the larger of `actual/estimated` and `estimated/actual`;
- total spill is `spill MB/loop * loops`, summed over all nodes.

Choose the node with greatest work and the node with greatest cardinality error.
Break either tie by lower node number. Output
`work=N#;misestimate=N#;spill=<n>MB`.
""",
        cases=[plan_case(6100 + index * 23) for index in range(12)],
    )


def incident_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    rows = []
    before_requests_total = 0
    after_requests_total = 0
    before_errors_total = 0
    after_errors_total = 0
    for index in range(5):
        before_requests = rng.randrange(40_000, 160_001, 10_000)
        after_requests = rng.randrange(40_000, 160_001, 10_000)
        denominator = rng.choice([1, 2, 4])
        sample = 1 / denominator
        before_errors = rng.randrange(denominator * 20, denominator * 401, denominator)
        after_errors = max(
            denominator,
            before_errors
            + rng.randrange(-denominator * 80, denominator * 161, denominator),
        )
        rows.append(
            (
                f"C{index + 1}",
                before_requests,
                after_requests,
                before_errors // denominator,
                after_errors // denominator,
                sample,
                before_errors,
                after_errors,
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
    cohort = max(rows, key=lambda row: (row[7] - row[6], -int(row[0][1:])))
    table = [
        "| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |",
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
                _,
                _,
            ) in rows
        ],
    ]
    return "\n".join(table), f"delta={delta:+.3f}pp;cohort={cohort[0]}"


def render_incident_cohorts() -> str:
    return render_problem(
        name="Staff Hard Sampled Incident Cohorts",
        description="Correct sampled errors before attributing an aggregate regression",
        problem="""
Request counts are full traffic. Error counts are sampled independently at the
listed rate, so divide observed errors by that rate before aggregating.

Compute aggregate after error rate minus aggregate before error rate in
percentage points. Identify cohort with largest increase in true error count,
breaking ties by lower cohort number. Output
`delta=<signed value to 3 decimals>pp;cohort=C#`.
""",
        cases=[incident_case(7100 + index * 29) for index in range(12)],
    )


def replay_lease(events: list[tuple[Any, ...]]) -> str:
    epoch = 0
    holder = "-"
    lease_until = -1
    value = 0
    commits = 0
    rejected = 0
    accepted_ids: set[str] = set()
    pending: dict[str, dict[str, Any]] = {}

    for event in events:
        kind = event[0]
        if kind == "grant":
            _, _time, event_epoch, node, until = event
            if event_epoch <= epoch or until < _time:
                rejected += 1
                continue
            epoch = event_epoch
            holder = node
            lease_until = until
            continue
        if kind == "write":
            _, time, event_epoch, node, request_id, write_value = event
            if (
                event_epoch != epoch
                or node != holder
                or time > lease_until
                or request_id in accepted_ids
            ):
                rejected += 1
                continue
            accepted_ids.add(request_id)
            pending[request_id] = {
                "epoch": epoch,
                "until": lease_until,
                "value": write_value,
                "acks": {node},
            }
            continue
        _, time, request_id, node = event
        write = pending.get(request_id)
        if (
            write is None
            or write["epoch"] != epoch
            or time > write["until"]
            or node in write["acks"]
        ):
            rejected += 1
            continue
        write["acks"].add(node)
        if len(write["acks"]) >= 2:
            value = int(write["value"])
            commits += 1
            del pending[request_id]

    return (
        f"epoch={epoch};holder={holder};value={value};"
        f"commits={commits};rejected={rejected}"
    )


def lease_case(seed: int, event_count: int = 30) -> tuple[str, str]:
    rng = random.Random(seed)
    nodes = ["A", "B", "C"]
    events: list[tuple[Any, ...]] = [("grant", 0, 1, "A", 7)]
    epoch = 1
    holder = "A"
    known_ids: list[str] = []
    next_id = 1
    for time in range(1, event_count + 1):
        choice = rng.random()
        if choice < 0.16:
            event_epoch = epoch + rng.choice([0, 1, 1, 2])
            node = rng.choice(nodes)
            until = time + rng.randint(3, 8)
            events.append(("grant", time, event_epoch, node, until))
            if event_epoch > epoch:
                epoch = event_epoch
                holder = node
        elif choice < 0.62:
            request_id = (
                rng.choice(known_ids)
                if known_ids and rng.random() < 0.22
                else f"r{next_id}"
            )
            if request_id == f"r{next_id}":
                known_ids.append(request_id)
                next_id += 1
            events.append(
                (
                    "write",
                    time,
                    epoch + rng.choice([0, 0, 0, -1, 1]),
                    holder if rng.random() < 0.68 else rng.choice(nodes),
                    request_id,
                    rng.randint(1, 99),
                )
            )
        else:
            request_id = rng.choice(known_ids) if known_ids else f"r{rng.randint(1, 3)}"
            events.append(("ack", time, request_id, rng.choice(nodes)))

    lines = []
    for event in events:
        lines.append(f"{event[0]}({','.join(str(value) for value in event[1:])})")
    return "```\n" + "\n".join(lines) + "\n```", replay_lease(events)


def render_lease_fencing() -> str:
    return render_problem(
        name="Staff Hard Lease and Quorum Trace",
        description="Reconcile fencing epochs, leases, deduplication, and quorum acks",
        problem="""
State starts with epoch `0`, no holder, value `0`, and zero commits.

- `grant(t,e,node,until)` succeeds only if `e` is greater than current epoch and
  `until >= t`; it replaces current epoch, holder, and lease.
- `write(t,e,node,id,value)` succeeds only for current epoch and holder, at or
  before lease expiry, and when `id` was never accepted. It creates a pending
  write and counts the holder as its first acknowledgement.
- `ack(t,id,node)` succeeds only for a pending write in current epoch, at or
  before that write's captured lease expiry, from a node not already counted.
  Its second distinct acknowledgement commits the value and removes the pending
  write.
- Every failed grant, write, or ack increments `rejected`. Accepted IDs remain
  consumed even if their pending write is later fenced out.

Output
`epoch=<n>;holder=<node>;value=<n>;commits=<n>;rejected=<n>`.
""",
        cases=[lease_case(8100 + index * 31) for index in range(12)],
    )


PATCH_CASES = [
    (
        """```go
if _, ok := cache[key]; !ok {
    cache[key] = load(key)
}
```""",
        "CHECK_THEN_ACT",
    ),
    (
        """```go
go func() { jobs <- job }()
close(jobs)
```""",
        "CLOSE_SEND_RACE",
    ),
    (
        """```text
request path: lock(account); lock(index)
compactor:    lock(index);   lock(account)
```""",
        "LOCK_ORDER",
    ),
    (
        """```python
tx = db.begin()
tx.insert(row)
events.publish("created", row.id)
tx.commit()
```""",
        "EARLY_PUBLISH",
    ),
    (
        """```python
for attempt in retries:
    balance += amount
    if dedupe.insert(request_id):
        return "ok"
```""",
        "RETRY_DUPLICATE",
    ),
    (
        """```sql
SELECT p.id
FROM parent p LEFT JOIN child c ON c.parent_id = p.id
WHERE c.active = true;
```""",
        "NULL_FILTER",
    ),
    (
        """```yaml
cache-key: "${compiler}-${source_hash}"
inputs:
  - source
  - compiler
  - dependency_lockfile
```""",
        "STALE_CACHE_KEY",
    ),
    (
        """```go
resp, err := client.Do(req)
if err != nil { return err }
if resp.StatusCode != 200 { return fmt.Errorf("bad status") }
defer resp.Body.Close()
```""",
        "RESOURCE_LEAK",
    ),
    (
        """```python
message.ack()
db.transaction(lambda tx: tx.apply(message))
```""",
        "EARLY_ACK",
    ),
    (
        """```python
db.transaction(lambda tx: tx.update_order(order))
db.transaction(lambda tx: tx.insert_audit(order))
```""",
        "PARTIAL_COMMIT",
    ),
    (
        """```python
if os.path.exists(path) and owner(path) == expected:
    return open(path).read()
```""",
        "TIME_OF_CHECK",
    ),
    (
        """```go
mu.Lock()
if len(queue) == 0 {
    cond.Wait()
}
item := queue[0]
mu.Unlock()
```""",
        "LOST_WAKEUP",
    ),
]


def render_patch_review() -> str:
    codebook = """
Use only these labels:

- `CHECK_THEN_ACT`: correctness depends on an unsynchronized check then mutation.
- `CLOSE_SEND_RACE`: a channel can close while another goroutine sends.
- `LOCK_ORDER`: inconsistent lock order permits deadlock.
- `EARLY_PUBLISH`: external event is published before its transaction commits.
- `RETRY_DUPLICATE`: retry performs a side effect before deduplication.
- `NULL_FILTER`: a post-join predicate unintentionally removes unmatched rows.
- `STALE_CACHE_KEY`: a declared input affecting output is absent from cache key.
- `RESOURCE_LEAK`: an acquired resource is not released on every later return.
- `EARLY_ACK`: work is acknowledged before durable state commits.
- `PARTIAL_COMMIT`: one logical invariant spans independent transactions.
- `TIME_OF_CHECK`: checked path identity can change before use.
- `LOST_WAKEUP`: condition wait is not guarded by a rechecking loop.

Output every applicable label alphabetically, comma-separated, with no prose.
"""
    return render_problem(
        name="Staff Hard Patch Failure Review",
        description="Identify subtle concurrency, transaction, SQL, and lifecycle defects",
        problem=codebook,
        cases=PATCH_CASES,
    )


def capacity_case(seed: int) -> tuple[str, str]:
    rng = random.Random(seed)
    zones = rng.choice([3, 4, 5])
    failed_zones = rng.choice([1, 1, 2])
    per_zone = rng.randint(3, 12)
    per_instance = rng.choice([700, 900, 1200, 1500])
    target = rng.choice([0.55, 0.6, 0.65, 0.7])
    demand = rng.randrange(8_000, 40_001, 500)
    required = math.ceil(demand / (per_instance * target))
    survivors = (zones - failed_zones) * per_zone
    shortfall = max(0, required - survivors)
    text = (
        f"Peak demand is {demand} requests/s. One instance sustains "
        f"{per_instance} requests/s at 100% utilization. Planning target is "
        f"{target * 100:g}% utilization. Deployment has {zones} zones with "
        f"{per_zone} instances per zone. It must tolerate loss of "
        f"{failed_zones} zone(s)."
    )
    return (
        text,
        f"required={required};survives={'yes' if shortfall == 0 else 'no'};"
        f"shortfall={shortfall}",
    )


def render_capacity() -> str:
    return render_problem(
        name="Staff Hard Failure-Domain Capacity",
        description="Size services at target utilization after correlated zone loss",
        problem="""
Required surviving instances are
`ceil(peak demand / (per-instance capacity * target utilization))`.
After the stated zone loss, compare that requirement with surviving deployed
instances. Output
`required=<n>;survives=<yes|no>;shortfall=<n>`.
""",
        cases=[capacity_case(9100 + index * 37) for index in range(12)],
    )


def dependency_closure(
    node: str, graph: dict[str, list[str]], sources: set[str]
) -> set[str]:
    if node in sources:
        return {node}
    result: set[str] = set()
    for dependency in graph[node]:
        result |= dependency_closure(dependency, graph, sources)
    return result


def cache_case(
    seed: int, source_count: int = 8, node_count: int = 6
) -> tuple[str, str]:
    rng = random.Random(seed)
    source_width = max(1, len(str(source_count)))
    sources = {f"S{index:0{source_width}d}" for index in range(1, source_count + 1)}
    graph: dict[str, list[str]] = {}
    available = sorted(sources)
    node_width = max(1, len(str(node_count)))
    max_dependencies = 4 if (source_count, node_count) == (8, 6) else 5
    for index in range(1, node_count + 1):
        name = f"N{index:0{node_width}d}"
        graph[name] = sorted(
            rng.sample(
                available,
                rng.randint(2, min(max_dependencies, len(available))),
            )
        )
        available.append(name)
    artifact = f"N{node_count:0{node_width}d}"
    dependencies = dependency_closure(artifact, graph, sources)
    changed_max = 4 if source_count == 8 else min(12, source_count)
    changed = set(rng.sample(sorted(sources), rng.randint(2, changed_max)))
    key_min = 3 if source_count == 8 else max(1, source_count // 3)
    key_sources = set(
        rng.sample(
            sorted(sources),
            rng.randint(key_min, source_count - 1),
        )
    )
    if seed % 2 == 0:
        key_sources |= changed & dependencies
    else:
        candidates = sorted(changed & dependencies)
        if candidates:
            key_sources.discard(rng.choice(candidates))
    missing = sorted((changed & dependencies) - key_sources)
    lines = [
        "Build graph:",
        *[
            f"- {node} <- {','.join(dependencies)}"
            for node, dependencies in graph.items()
        ],
        f"- artifact: {artifact}",
        f"- changed sources: {','.join(sorted(changed))}",
        f"- cache key source versions: {','.join(sorted(key_sources))}",
    ]
    return (
        "\n".join(lines),
        f"stale={'yes' if missing else 'no'};missing={','.join(missing) or '-'}",
    )


def render_cache_provenance() -> str:
    return render_problem(
        name="Staff Hard Build Cache Provenance",
        description="Trace transitive build inputs and detect stale cache hits",
        problem="""
Every graph edge `X <- A,B` means X's bytes depend on A and B transitively.
The artifact cache key contains only the listed source versions. A stale hit is
possible when a changed source affects the artifact but its version is absent
from the key. Ignore changed sources outside the artifact's transitive closure.

Output `stale=<yes|no>;missing=<alphabetical comma list or ->`.
""",
        cases=[cache_case(10100 + index * 41) for index in range(12)],
    )


def render_lease_fencing_xxl() -> str:
    return render_problem(
        name="Staff XXL Lease and Quorum Reconciliation",
        description="Reconcile very large fenced lease and quorum histories",
        problem="""
State starts with epoch `0`, no holder, value `0`, and zero commits.

- `grant(t,e,node,until)` succeeds only if `e` is greater than current epoch and
  `until >= t`; it replaces current epoch, holder, and lease.
- `write(t,e,node,id,value)` succeeds only for current epoch and holder, at or
  before lease expiry, and when `id` was never accepted. It creates a pending
  write and counts the holder as its first acknowledgement.
- `ack(t,id,node)` succeeds only for a pending write in current epoch, at or
  before that write's captured lease expiry, from a node not already counted.
  Its second distinct acknowledgement commits the value and removes the pending
  write.
- Every failed grant, write, or ack increments `rejected`. Accepted IDs remain
  consumed even if their pending write is later fenced out.

Output
`epoch=<n>;holder=<node>;value=<n>;commits=<n>;rejected=<n>`.
""",
        cases=[lease_case(11100 + index * 43, event_count=300) for index in range(3)],
        weight=90,
    )


def render_cache_provenance_xxl() -> str:
    return render_problem(
        name="Staff XXL Build Cache Provenance",
        description="Trace very large transitive build graphs for stale cache risk",
        problem="""
Every graph edge `X <- A,B` means X's bytes depend on A and B transitively.
The artifact cache key contains only the listed source versions. A stale hit is
possible when a changed source affects the artifact but its version is absent
from the key. Ignore changed sources outside the artifact's transitive closure.

Output `stale=<yes|no>;missing=<alphabetical comma list or ->`.
""",
        cases=[
            cache_case(
                12100 + index * 47,
                source_count=40,
                node_count=100,
            )
            for index in range(3)
        ],
        weight=90,
    )


def generated_files() -> dict[Path, str]:
    return {
        PROBLEMS
        / "engineering_analysis"
        / "register_linearizability_hard.md": render_linearizability(),
        PROBLEMS
        / "engineering_analysis"
        / "incident_cohorts_hard.md": render_incident_cohorts(),
        PROBLEMS
        / "engineering_analysis"
        / "lease_fencing_hard.md": render_lease_fencing(),
        PROBLEMS
        / "engineering_analysis"
        / "failure_domain_capacity_hard.md": render_capacity(),
        PROBLEMS / "query_plans" / "sql_result_semantics_hard.md": (
            render_sql_semantics()
        ),
        PROBLEMS / "query_plans" / "plan_accounting_hard.md": (
            render_plan_accounting()
        ),
        PROBLEMS / "code_review" / "patch_failure_review_hard.md": (
            render_patch_review()
        ),
        PROBLEMS / "engineering_analysis" / "build_cache_provenance_hard.md": (
            render_cache_provenance()
        ),
        PROBLEMS
        / "engineering_analysis"
        / "lease_quorum_reconciliation_xxl.md": render_lease_fencing_xxl(),
        PROBLEMS
        / "engineering_analysis"
        / "build_cache_provenance_xxl.md": render_cache_provenance_xxl(),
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
