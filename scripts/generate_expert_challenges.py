#!/usr/bin/env -S uv run
"""Generate deterministic expert benchmark challenges with computed answers."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from heapq import heappop, heappush
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parent.parent
BASE36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@dataclass(frozen=True)
class Challenge:
    path: str
    name: str
    description: str
    instructions: str
    cases: tuple[dict, ...]
    solve: Callable[[dict], str]
    category: str
    weight: float = 15.0
    alternate_solve: Callable[[dict], str] | None = None


def _rng(label: str) -> random.Random:
    return random.Random(int(hashlib.sha256(label.encode()).hexdigest()[:16], 16))


def _json(value) -> str:
    return json.dumps(value, indent=2, sort_keys=True)


def _ledger_cases() -> tuple[dict, ...]:
    cases = []
    accounts = "ABCDE"
    for case_index in range(4):
        rng = _rng(f"ledger-{case_index}")
        events = []
        reversible = []
        for index in range(24 + case_index * 3):
            event_id = f"e{index:02d}"
            op = rng.choice(("credit", "debit", "transfer"))
            if op == "transfer":
                source, target = rng.sample(list(accounts), 2)
                event = {
                    "id": event_id,
                    "op": op,
                    "source": source,
                    "target": target,
                    "amount": rng.randint(4, 39),
                }
            else:
                event = {
                    "id": event_id,
                    "op": op,
                    "account": rng.choice(accounts),
                    "amount": rng.randint(3, 45),
                }
            events.append(event)
            reversible.append(event_id)
            if index in {5, 13}:
                events.append(dict(event))
            if index in {8, 16, 21}:
                events.append(
                    {
                        "id": f"r{index:02d}",
                        "op": "reverse",
                        "target": rng.choice(reversible),
                    }
                )
        cases.append(
            {
                "balances": {account: rng.randint(60, 160) for account in accounts},
                "events": events,
            }
        )
    return tuple(cases)


def _solve_ledger(case: dict) -> str:
    balances = dict(case["balances"])
    seen = set()
    effects = {}
    reversed_ids = set()
    for event in case["events"]:
        event_id = event["id"]
        if event_id in seen:
            continue
        seen.add(event_id)
        op = event["op"]
        delta = defaultdict(int)
        if op == "credit":
            delta[event["account"]] += event["amount"]
        elif op == "debit":
            delta[event["account"]] -= event["amount"]
        elif op == "transfer":
            delta[event["source"]] -= event["amount"]
            delta[event["target"]] += event["amount"]
        elif op == "reverse":
            target = event["target"]
            if target in effects and target not in reversed_ids:
                for account, amount in effects[target].items():
                    balances[account] -= amount
                reversed_ids.add(target)
            continue
        for account, amount in delta.items():
            balances[account] += amount
        effects[event_id] = dict(delta)
    return ";".join(f"{account}={balances[account]}" for account in sorted(balances))


def _register_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"register-{case_index}")
        registers = {name: rng.randrange(97) for name in "ABCD"}
        program = []
        for _ in range(13 + case_index):
            op = rng.choice(("addmul", "xoradd", "swap", "rotate", "squareadd"))
            if op == "swap":
                left, right = rng.sample(list(registers), 2)
                program.append({"op": op, "left": left, "right": right})
            elif op == "rotate":
                program.append({"op": op, "registers": rng.sample(list(registers), 3)})
            else:
                dst, source = rng.sample(list(registers), 2)
                program.append(
                    {
                        "op": op,
                        "dst": dst,
                        "source": source,
                        "amount": rng.randint(2, 19),
                    }
                )
        cases.append(
            {"mod": 97, "rounds": 5 + case_index, "registers": registers, "program": program}
        )
    return tuple(cases)


def _solve_registers(case: dict) -> str:
    registers = dict(case["registers"])
    mod = case["mod"]
    for _ in range(case["rounds"]):
        for instruction in case["program"]:
            op = instruction["op"]
            if op == "swap":
                left, right = instruction["left"], instruction["right"]
                registers[left], registers[right] = registers[right], registers[left]
            elif op == "rotate":
                first, second, third = instruction["registers"]
                registers[first], registers[second], registers[third] = (
                    registers[second],
                    registers[third],
                    registers[first],
                )
            elif op == "addmul":
                dst, source = instruction["dst"], instruction["source"]
                registers[dst] = (
                    registers[dst] + registers[source] * instruction["amount"]
                ) % mod
            elif op == "xoradd":
                dst, source = instruction["dst"], instruction["source"]
                registers[dst] = (
                    (registers[dst] ^ registers[source]) + instruction["amount"]
                ) % mod
            elif op == "squareadd":
                dst, source = instruction["dst"], instruction["source"]
                registers[dst] = (
                    registers[dst] * registers[dst]
                    + registers[source]
                    + instruction["amount"]
                ) % mod
    return ";".join(f"{name}={registers[name]}" for name in sorted(registers))


def _graph_cases() -> tuple[dict, ...]:
    cases = []
    nodes = list("ABCDEFGH")
    for case_index in range(4):
        rng = _rng(f"graph-{case_index}")
        edge_map = {}
        for index, node in enumerate(nodes):
            edge_map[(node, nodes[(index + 1) % len(nodes)])] = rng.randint(2, 11)
            edge_map[(nodes[(index + 1) % len(nodes)], node)] = rng.randint(2, 11)
        while len(edge_map) < 24:
            source, target = rng.sample(nodes, 2)
            edge_map[(source, target)] = rng.randint(1, 17)
        operations = []
        edge_keys = list(edge_map)
        for index in range(14 + case_index * 2):
            if index % 3 == 2:
                source, target = rng.sample(nodes, 2)
                operations.append({"op": "query", "source": source, "target": target})
            elif index % 4 == 0:
                source, target = rng.choice(edge_keys)
                operations.append({"op": "remove", "source": source, "target": target})
            else:
                source, target = rng.sample(nodes, 2)
                operations.append(
                    {
                        "op": "set",
                        "source": source,
                        "target": target,
                        "weight": rng.randint(1, 19),
                    }
                )
        cases.append(
            {
                "nodes": nodes,
                "edges": [
                    {"source": source, "target": target, "weight": weight}
                    for (source, target), weight in sorted(edge_map.items())
                ],
                "operations": operations,
            }
        )
    return tuple(cases)


def _shortest_path(nodes, edges, source, target):
    adjacency = defaultdict(list)
    for (left, right), weight in edges.items():
        adjacency[left].append((right, weight))
    distances = {source: 0}
    heap = [(0, source)]
    while heap:
        distance, node = heappop(heap)
        if distance != distances[node]:
            continue
        if node == target:
            return distance
        for neighbor, weight in adjacency[node]:
            candidate = distance + weight
            if candidate < distances.get(neighbor, float("inf")):
                distances[neighbor] = candidate
                heappush(heap, (candidate, neighbor))
    return None


def _solve_graph(case: dict) -> str:
    edges = {
        (edge["source"], edge["target"]): edge["weight"] for edge in case["edges"]
    }
    answers = []
    for operation in case["operations"]:
        key = (operation["source"], operation["target"])
        if operation["op"] == "set":
            edges[key] = operation["weight"]
        elif operation["op"] == "remove":
            edges.pop(key, None)
        else:
            distance = _shortest_path(case["nodes"], edges, *key)
            answers.append("unreachable" if distance is None else str(distance))
    return ",".join(answers)


def _modular_cases() -> tuple[dict, ...]:
    cases = []
    primes = (1009, 1013, 1019, 1021)
    for case_index, mod in enumerate(primes):
        rng = _rng(f"modular-{case_index}")
        steps = []
        for _ in range(18 + case_index * 2):
            op = rng.choice(("mul_add", "square_add", "pow_add", "invert_add"))
            steps.append(
                {
                    "op": op,
                    "factor": rng.randint(2, 29),
                    "amount": rng.randint(1, 51),
                    "power": rng.randint(2, 7),
                }
            )
        cases.append({"mod": mod, "start": rng.randrange(1, mod), "steps": steps})
    return tuple(cases)


def _solve_modular(case: dict) -> str:
    value = case["start"]
    mod = case["mod"]
    for step in case["steps"]:
        op = step["op"]
        if op == "mul_add":
            value = value * step["factor"] + step["amount"]
        elif op == "square_add":
            value = value * value + step["amount"]
        elif op == "pow_add":
            value = pow(value, step["power"], mod) + step["amount"]
        elif op == "invert_add":
            value = pow(value or 1, -1, mod) + step["amount"]
        value %= mod
    return str(value)


def _automaton_cases() -> tuple[dict, ...]:
    return (
        {"length": 28, "ones": 13, "max_run": 3, "forbidden": ["000", "1111"], "prefix": "10", "suffix": "01"},
        {"length": 31, "ones": 15, "max_run": 2, "forbidden": ["000", "111", "10101"], "prefix": "01", "suffix": "10"},
        {"length": 34, "ones": 17, "max_run": 3, "forbidden": ["0000", "1111", "01010"], "prefix": "110", "suffix": "001"},
        {"length": 36, "ones": 16, "max_run": 3, "forbidden": ["0000", "1111", "10001"], "prefix": "101", "suffix": "010"},
    )


def _solve_automaton(case: dict) -> str:
    length = case["length"]
    suffix = case["suffix"]
    forbidden = tuple(case["forbidden"])
    tail_size = max(max(map(len, forbidden)), case["max_run"] + 1) - 1

    @lru_cache(maxsize=None)
    def count(position: int, ones: int, tail: str) -> int:
        if ones > case["ones"]:
            return 0
        if position == length:
            return int(ones == case["ones"] and tail.endswith(suffix))
        total = 0
        for bit in "01":
            candidate = tail + bit
            if any(candidate.endswith(pattern) for pattern in forbidden):
                continue
            if len(candidate) >= case["max_run"] + 1:
                run = candidate[-(case["max_run"] + 1) :]
                if len(set(run)) == 1:
                    continue
            total += count(position + 1, ones + (bit == "1"), candidate[-tail_size:])
        return total

    prefix = case["prefix"]
    return str(count(len(prefix), prefix.count("1"), prefix[-tail_size:]))


def _knapsack_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"knapsack-{case_index}")
        items = [
            {
                "name": chr(ord("A") + index),
                "weight": rng.randint(2, 13),
                "volume": rng.randint(2, 11),
                "value": rng.randint(8, 39),
            }
            for index in range(16)
        ]
        exclusions = [rng.sample([item["name"] for item in items], 2) for _ in range(6)]
        dependencies = {}
        for index in range(7, 16, 3):
            dependencies[items[index]["name"]] = items[rng.randrange(index)]["name"]
        cases.append(
            {
                "capacity": {"weight": 39 + case_index * 2, "volume": 35 + case_index},
                "items": items,
                "exclusions": exclusions,
                "dependencies": dependencies,
            }
        )
    return tuple(cases)


def _solve_knapsack(case: dict) -> str:
    items = case["items"]
    exclusions = {frozenset(pair) for pair in case["exclusions"]}
    dependencies = case["dependencies"]
    best = (-1, ())
    for mask in range(1 << len(items)):
        chosen = tuple(items[index]["name"] for index in range(len(items)) if mask >> index & 1)
        chosen_set = set(chosen)
        if any(pair <= chosen_set for pair in exclusions):
            continue
        if any(name in chosen_set and required not in chosen_set for name, required in dependencies.items()):
            continue
        selected = [item for item in items if item["name"] in chosen_set]
        if sum(item["weight"] for item in selected) > case["capacity"]["weight"]:
            continue
        if sum(item["volume"] for item in selected) > case["capacity"]["volume"]:
            continue
        candidate = (sum(item["value"] for item in selected), chosen)
        if candidate[0] > best[0] or (candidate[0] == best[0] and candidate[1] < best[1]):
            best = candidate
    return f"value={best[0]};items={','.join(best[1])}"


def _window_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"window-{case_index}")
        events = []
        for index in range(38 + case_index * 4):
            event = {
                "id": f"e{index:02d}",
                "ts": rng.randint(0, 119),
                "account": rng.choice(list("ABC")),
                "delta": rng.randint(-18, 28),
            }
            events.append(event)
            if index in {7, 19, 31}:
                events.append(dict(event))
        rng.shuffle(events)
        cases.append(
            {
                "events": events,
                "windows": [[0, 29], [20, 54], [45, 79], [70, 109], [90, 119]],
            }
        )
    return tuple(cases)


def _solve_windows(case: dict) -> str:
    deduped = {}
    for event in case["events"]:
        deduped.setdefault(event["id"], event)
    answers = []
    for start, end in case["windows"]:
        totals = defaultdict(int)
        for event in deduped.values():
            if start <= event["ts"] <= end:
                totals[event["account"]] += event["delta"]
        answers.append(
            f"{start}-{end}:" + ",".join(f"{account}={totals[account]}" for account in "ABC")
        )
    return ";".join(answers)


def _grid_cases() -> tuple[dict, ...]:
    cases = []
    directions = "NESW"
    for case_index in range(4):
        rng = _rng(f"grid-{case_index}")
        blocked = sorted({tuple(rng.sample(range(9), 2)) for _ in range(14)})
        commands = []
        for _ in range(28 + case_index * 3):
            if rng.random() < 0.35:
                commands.append({"turn": rng.choice(("L", "R"))})
            else:
                commands.append({"move": rng.randint(1, 9)})
        available_starts = [
            (x, y) for x in range(9) for y in range(9) if (x, y) not in blocked
        ]
        start_x, start_y = rng.choice(available_starts)
        cases.append(
            {
                "width": 9,
                "height": 9,
                "blocked": blocked,
                "start": {"x": start_x, "y": start_y, "direction": rng.choice(directions)},
                "commands": commands,
            }
        )
    return tuple(cases)


def _solve_grid_with_north_delta(case: dict, north_delta: int) -> str:
    blocked = {tuple(cell) for cell in case["blocked"]}
    x, y = case["start"]["x"], case["start"]["y"]
    direction = case["start"]["direction"]
    directions = "NESW"
    deltas = {
        "N": (0, north_delta),
        "E": (1, 0),
        "S": (0, -north_delta),
        "W": (-1, 0),
    }
    visited = {(x, y)}
    for command in case["commands"]:
        if "turn" in command:
            offset = 1 if command["turn"] == "R" else -1
            direction = directions[(directions.index(direction) + offset) % 4]
            continue
        for _ in range(command["move"]):
            dx, dy = deltas[direction]
            candidate = ((x + dx) % case["width"], (y + dy) % case["height"])
            if candidate in blocked:
                break
            x, y = candidate
            visited.add(candidate)
    return f"x={x};y={y};dir={direction};visited={len(visited)}"


def _solve_grid(case: dict) -> str:
    return _solve_grid_with_north_delta(case, -1)


def _solve_grid_cartesian(case: dict) -> str:
    return _solve_grid_with_north_delta(case, 1)


def _checksum_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(5):
        rng = _rng(f"checksum-{case_index}")
        text = "".join(rng.choice("abcdefXYZ0123456789-_:/ ") for _ in range(74 + case_index * 7))
        cases.append({"text": text, "chunk": 5 + case_index % 3, "offset": 7 + case_index})
    return tuple(cases)


def _solve_checksum(case: dict) -> str:
    cleaned = "".join(char for char in case["text"].upper() if char.isalnum())
    encoded = "".join(
        BASE36[(BASE36.index(char) + case["offset"] + index * 7) % 36]
        for index, char in enumerate(cleaned)
    )
    chunks = [encoded[index : index + case["chunk"]] for index in range(0, len(encoded), case["chunk"])]
    transformed = "".join(chunk[::-1] for chunk in chunks[::-1])
    checksum = sum((index + 1) * BASE36.index(char) for index, char in enumerate(transformed)) % 10007
    return f"{transformed}|{checksum:04d}"


def _transaction_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"transaction-{case_index}")
        operations = []
        depth = 0
        for index in range(34 + case_index * 3):
            choice = rng.random()
            if choice < 0.18:
                operations.append({"op": "begin"})
                depth += 1
            elif choice < 0.3 and depth:
                operations.append({"op": rng.choice(("commit", "rollback"))})
                depth -= 1
            elif choice < 0.55:
                operations.append({"op": "add", "key": rng.choice(list("ABCDE")), "value": rng.randint(-9, 14)})
            elif choice < 0.78:
                operations.append({"op": "set", "key": rng.choice(list("ABCDE")), "value": rng.randint(-15, 30)})
            else:
                left, right = rng.sample(list("ABCDE"), 2)
                operations.append({"op": "swap", "left": left, "right": right})
        while depth:
            operations.append({"op": rng.choice(("commit", "rollback"))})
            depth -= 1
        cases.append({"initial": {key: rng.randint(0, 20) for key in "ABCDE"}, "operations": operations})
    return tuple(cases)


def _solve_transactions(case: dict) -> str:
    state = dict(case["initial"])
    snapshots = []
    for operation in case["operations"]:
        op = operation["op"]
        if op == "begin":
            snapshots.append(dict(state))
        elif op == "commit":
            snapshots.pop()
        elif op == "rollback":
            state = snapshots.pop()
        elif op == "add":
            state[operation["key"]] += operation["value"]
        elif op == "set":
            state[operation["key"]] = operation["value"]
        elif op == "swap":
            left, right = operation["left"], operation["right"]
            state[left], state[right] = state[right], state[left]
    return ";".join(f"{key}={state[key]}" for key in sorted(state))


def _temporal_cases() -> tuple[dict, ...]:
    cases = []
    offsets = ("-05:00", "-04:00", "+00:00", "+01:00", "+05:30")
    base = datetime(2026, 3, 8, 4, tzinfo=timezone.utc)
    for case_index in range(4):
        rng = _rng(f"temporal-{case_index}")
        sessions = []
        for index in range(19 + case_index * 2):
            start_utc = base + timedelta(minutes=rng.randint(0, 360))
            offset = rng.choice(offsets)
            offset_hours, offset_minutes = map(int, offset[1:].split(":"))
            delta = timedelta(hours=offset_hours, minutes=offset_minutes)
            if offset.startswith("-"):
                delta = -delta
            local = start_utc + delta
            sessions.append(
                {
                    "id": f"s{index:02d}",
                    "start": local.strftime("%Y-%m-%dT%H:%M") + offset,
                    "duration_minutes": rng.randint(18, 87),
                }
            )
        cases.append({"sessions": sessions})
    return tuple(cases)


def _solve_temporal(case: dict) -> str:
    events = []
    for session in case["sessions"]:
        start = datetime.fromisoformat(session["start"]).astimezone(timezone.utc)
        end = start + timedelta(minutes=session["duration_minutes"])
        events.append((start, 1))
        events.append((end, -1))
    active = 0
    peak = 0
    busy_minutes = 0
    previous = None
    for timestamp, delta in sorted(events, key=lambda event: (event[0], event[1])):
        if previous is not None and active:
            busy_minutes += int((timestamp - previous).total_seconds() // 60)
        active += delta
        peak = max(peak, active)
        previous = timestamp
    return f"busy={busy_minutes};peak={peak}"


def _schedule_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"schedule-{case_index}")
        names = [chr(ord("A") + index) for index in range(15)]
        tasks = []
        for index, name in enumerate(names):
            possible = names[:index]
            dependencies = sorted(rng.sample(possible, min(len(possible), rng.randint(0, 3))))
            tasks.append({"name": name, "duration": rng.randint(2, 13), "dependencies": dependencies})
        cases.append({"workers": 3, "tasks": tasks})
    return tuple(cases)


def _solve_schedule(case: dict) -> str:
    tasks = {task["name"]: task for task in case["tasks"]}
    completed = []
    started = set()
    running = []
    now = 0
    while len(completed) < len(tasks):
        free = case["workers"] - len(running)
        ready = sorted(
            name
            for name, task in tasks.items()
            if name not in started and set(task["dependencies"]) <= set(completed)
        )
        for name in ready[:free]:
            started.add(name)
            heappush(running, (now + tasks[name]["duration"], name))
        now = running[0][0]
        while running and running[0][0] == now:
            _, name = heappop(running)
            completed.append(name)
    return f"makespan={now};order={','.join(completed)}"


def _stack_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"stack-{case_index}")
        stack = [rng.randrange(20) for _ in range(5)]
        depth = len(stack)
        tokens = []
        for _ in range(32 + case_index * 2):
            options = ["push", "dup", "mod"]
            if depth >= 2:
                options.extend(("add", "mul", "xor", "swap"))
            if depth >= 3:
                options.append("rot")
            op = rng.choice(options)
            if op == "push":
                tokens.append({"op": op, "value": rng.randint(1, 29)})
                depth += 1
            elif op == "mod":
                tokens.append({"op": op, "value": rng.randint(3, 19)})
            else:
                tokens.append({"op": op})
                if op in {"add", "mul", "xor"}:
                    depth -= 1
        cases.append({"stack": stack, "tokens": tokens})
    return tuple(cases)


def _solve_stack(case: dict) -> str:
    stack = list(case["stack"])
    for token in case["tokens"]:
        op = token["op"]
        if op == "push":
            stack.append(token["value"])
        elif op == "dup":
            stack.append(stack[-1])
        elif op == "swap":
            stack[-1], stack[-2] = stack[-2], stack[-1]
        elif op == "rot":
            stack[-3:] = stack[-2:] + stack[-3:-2]
        elif op == "mod":
            stack[-1] %= token["value"]
        else:
            right, left = stack.pop(), stack.pop()
            if op == "add":
                stack.append(left + right)
            elif op == "mul":
                stack.append(left * right)
            elif op == "xor":
                stack.append(left ^ right)
    return ",".join(map(str, stack))


def _cellular_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"cellular-{case_index}")
        rows = ["".join(rng.choice("01") for _ in range(9)) for _ in range(9)]
        cases.append({"rows": rows, "rounds": 7 + case_index})
    return tuple(cases)


def _solve_cellular(case: dict) -> str:
    grid = [[char == "1" for char in row] for row in case["rows"]]
    height, width = len(grid), len(grid[0])
    for _ in range(case["rounds"]):
        next_grid = []
        for y in range(height):
            row = []
            for x in range(width):
                neighbors = sum(
                    grid[(y + dy) % height][(x + dx) % width]
                    for dx in (-1, 0, 1)
                    for dy in (-1, 0, 1)
                    if (dx, dy) != (0, 0)
                )
                row.append(neighbors == 3 or (grid[y][x] and neighbors == 2))
            next_grid.append(row)
        grid = next_grid
    rows = ["".join("1" if cell else "0" for cell in row) for row in grid]
    return "/".join(rows) + f"|live={sum(sum(row) for row in grid)}"


def _interval_cases() -> tuple[dict, ...]:
    cases = []
    for case_index in range(4):
        rng = _rng(f"interval-{case_index}")
        operations = []
        for _ in range(28 + case_index * 3):
            start = rng.randint(0, 75)
            operations.append({"op": rng.choice(("add", "remove")), "start": start, "end": start + rng.randint(1, 18)})
        cases.append({"operations": operations})
    return tuple(cases)


def _solve_intervals(case: dict) -> str:
    points = set()
    for operation in case["operations"]:
        values = set(range(operation["start"], operation["end"]))
        if operation["op"] == "add":
            points |= values
        else:
            points -= values
    intervals = []
    for point in sorted(points):
        if not intervals or point != intervals[-1][1]:
            intervals.append([point, point + 1])
        else:
            intervals[-1][1] += 1
    return ",".join(f"[{start},{end})" for start, end in intervals) + f"|length={len(points)}"


def _register_xl_cases(variant: int) -> tuple[dict, ...]:
    cases = []
    for case_index in range(3):
        rng = _rng(f"register-xl-{variant}-{case_index}")
        registers = {name: rng.randrange(997) for name in "ABCDEF"}
        program = []
        for _ in range(24 + variant * 3 + case_index * 2):
            op = rng.choice(("addmul", "xoradd", "swap", "rotate", "squareadd"))
            if op == "swap":
                left, right = rng.sample(list(registers), 2)
                program.append({"op": op, "left": left, "right": right})
            elif op == "rotate":
                program.append({"op": op, "registers": rng.sample(list(registers), 3)})
            else:
                dst, source = rng.sample(list(registers), 2)
                program.append(
                    {
                        "op": op,
                        "dst": dst,
                        "source": source,
                        "amount": rng.randint(3, 47),
                    }
                )
        cases.append(
            {
                "mod": 997,
                "rounds": 8 + variant + case_index,
                "registers": registers,
                "program": program,
            }
        )
    return tuple(cases)


def _automaton_xl_cases(variant: int) -> tuple[dict, ...]:
    templates = (
        {
            "max_run": 3,
            "forbidden": ["0000", "1111", "010101"],
            "prefix": "110",
            "suffix": "001",
        },
        {
            "max_run": 3,
            "forbidden": ["000", "1111", "10101"],
            "prefix": "10",
            "suffix": "011",
        },
        {
            "max_run": 3,
            "forbidden": ["0000", "111", "10001"],
            "prefix": "011",
            "suffix": "010",
        },
    )
    cases = []
    for case_index, template in enumerate(templates):
        length = 58 + variant * 6 + case_index * 4
        cases.append(
            {
                "length": length,
                "ones": length // 2 + case_index - 1,
                **template,
            }
        )
    return tuple(cases)


def _knapsack_xl_cases(variant: int) -> tuple[dict, ...]:
    cases = []
    for case_index in range(3):
        rng = _rng(f"knapsack-xl-{variant}-{case_index}")
        items = [
            {
                "name": chr(ord("A") + index),
                "weight": rng.randint(2, 16),
                "volume": rng.randint(2, 14),
                "value": rng.randint(9, 53),
            }
            for index in range(19)
        ]
        names = [item["name"] for item in items]
        exclusions = [rng.sample(names, 2) for _ in range(10)]
        dependencies = {}
        for index in range(10, 19, 2):
            dependencies[items[index]["name"]] = items[rng.randrange(index)]["name"]
        cases.append(
            {
                "capacity": {
                    "weight": 52 + variant * 3 + case_index * 2,
                    "volume": 48 + variant * 2 + case_index,
                },
                "items": items,
                "exclusions": exclusions,
                "dependencies": dependencies,
            }
        )
    return tuple(cases)


def _checksum_xl_cases(variant: int) -> tuple[dict, ...]:
    cases = []
    for case_index in range(3):
        rng = _rng(f"checksum-xl-{variant}-{case_index}")
        text = "".join(
            rng.choice("abcdefXYZ0123456789-_:/ ")
            for _ in range(165 + variant * 23 + case_index * 17)
        )
        cases.append(
            {
                "text": text,
                "chunk": 7 + (variant + case_index) % 4,
                "offset": 13 + variant * 3 + case_index,
            }
        )
    return tuple(cases)


def _cellular_xl_cases(variant: int) -> tuple[dict, ...]:
    cases = []
    size = 12 + variant
    for case_index in range(3):
        rng = _rng(f"cellular-xl-{variant}-{case_index}")
        rows = ["".join(rng.choice("01") for _ in range(size)) for _ in range(size)]
        cases.append({"rows": rows, "rounds": 12 + variant * 2 + case_index * 2})
    return tuple(cases)


def _xl_challenges() -> tuple[Challenge, ...]:
    challenges = []
    for variant, label in enumerate("ABC", 1):
        challenges.extend(
            (
                Challenge(
                    f"reasoning/register_machine_xl_{label.lower()}.md",
                    f"Expert XL Register Machine {label}",
                    "Trace larger repeated modular register programs",
                    "Execute program sequentially for given number of rounds. Every arithmetic update is reduced modulo `mod`. `addmul` sets dst to dst + source * amount. `xoradd` sets dst to (dst XOR source) + amount. `squareadd` sets dst to dst*dst + source + amount. `swap` exchanges listed registers. `rotate` changes values at listed `(first, second, third)` registers to their old `(second, third, first)` values. Return registers sorted by name as `A=...;B=...`.",
                    _register_xl_cases(variant),
                    _solve_registers,
                    "reasoning",
                    30.0,
                ),
                Challenge(
                    f"math/automaton_counting_xl_{label.lower()}.md",
                    f"Expert XL Automaton Counting {label}",
                    "Count larger constrained binary languages exactly",
                    "Count binary strings of exact `length` that start with `prefix`, end with `suffix`, contain exact `ones` one-bits, contain none of listed forbidden substrings, and never contain run longer than `max_run`. Return the exact count as a decimal numeral using digits only. Do not return code, a formula, a coefficient expression, or an unevaluated sum.",
                    _automaton_xl_cases(variant),
                    _solve_automaton,
                    "math",
                    30.0,
                ),
                Challenge(
                    f"math/constrained_knapsack_xl_{label.lower()}.md",
                    f"Expert XL Constrained Knapsack {label}",
                    "Optimize larger two-capacity selections with dependencies and exclusions",
                    "Choose subset of items maximizing total value while weight and volume stay within capacities. Exclusion pairs cannot both be selected. If item appears as dependency-map key, selecting it requires mapped item. On value tie choose lexicographically smallest sorted item-name tuple. Return `value=...;items=A,B,...`.",
                    _knapsack_xl_cases(variant),
                    _solve_knapsack,
                    "math",
                    30.0,
                ),
                Challenge(
                    f"instruction_following/checksum_pipeline_xl_{label.lower()}.md",
                    f"Expert XL Checksum Formatting Pipeline {label}",
                    "Apply exact transformations to longer alphanumeric streams",
                    "Uppercase text and remove non-alphanumeric characters. For each remaining char at zero-based index i, locate char in `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`, shift index by `offset + 7*i` modulo 36, and encode. Split encoded text into chunks of `chunk` chars, reverse chunk order, then reverse chars within each chunk. Checksum is sum of `(one-based index * base36 value)` modulo 10007 over transformed text. Return `TRANSFORMED|NNNN` with four-digit checksum.",
                    _checksum_xl_cases(variant),
                    _solve_checksum,
                    "instruction_following",
                    30.0,
                ),
                Challenge(
                    f"reasoning/toroidal_cellular_automaton_xl_{label.lower()}.md",
                    f"Expert XL Toroidal Cellular Automaton {label}",
                    "Simulate larger wrapped cellular automata",
                    "Simulate Conway Life for given rounds on toroidal grid: all edges wrap. Live cell survives with 2 or 3 live neighbors; dead cell becomes live with exactly 3. Return final rows joined by `/`, then `|live=N`.",
                    _cellular_xl_cases(variant),
                    _solve_cellular,
                    "reasoning",
                    30.0,
                ),
            )
        )
    return tuple(
        challenge
        for challenge in challenges
        if challenge.name not in REMOVED_XL_CHALLENGES
    )


# No model earned full credit on these variants, and many runs ended at the
# output cap. Their seeds stay in the variant loop so A and B do not change.
REMOVED_XL_CHALLENGES = frozenset(
    {
        "Expert XL Automaton Counting C",
        "Expert XL Toroidal Cellular Automaton C",
    }
)


CHALLENGES = (
    Challenge(
        "reasoning/ledger_replay_expert.md",
        "Expert Ledger Replay",
        "Replay duplicate-safe financial events with one-time reversals",
        "Replay events in order. Ignore any event whose `id` was already seen. Credits add, debits subtract, and transfers subtract from source while adding to target. A `reverse` event negates target event effect only if target was previously applied and was not already reversed. Return balances sorted by account as `A=...;B=...`.",
        _ledger_cases(),
        _solve_ledger,
        "reasoning",
    ),
    Challenge(
        "reasoning/register_machine_expert.md",
        "Expert Register Machine",
        "Trace repeated modular register mutations",
        "Execute program sequentially for given number of rounds. Every arithmetic update is reduced modulo `mod`. `addmul` sets dst to dst + source * amount. `xoradd` sets dst to (dst XOR source) + amount. `squareadd` sets dst to dst*dst + source + amount. `swap` exchanges listed registers. `rotate` changes values at listed `(first, second, third)` registers to their old `(second, third, first)` values. Return registers sorted by name as `A=...;B=...`.",
        _register_cases(),
        _solve_registers,
        "reasoning",
    ),
    Challenge(
        "reasoning/dynamic_graph_routes_expert.md",
        "Expert Dynamic Graph Routes",
        "Track shortest paths through directed weighted graph mutations",
        "Start with directed weighted edges. Process operations sequentially: `set` replaces or creates directed edge weight, `remove` removes directed edge if present, and `query` asks shortest directed-path distance using current graph. Return query answers comma-separated, using `unreachable` when needed.",
        _graph_cases(),
        _solve_graph,
        "reasoning",
    ),
    Challenge(
        "math/modular_pipeline_expert.md",
        "Expert Modular Pipeline",
        "Evaluate long modular arithmetic pipelines",
        "Start with `start`. Apply each step then reduce modulo `mod`. `mul_add`: value*factor+amount. `square_add`: value*value+amount. `pow_add`: value**power+amount. `invert_add`: modular inverse of value (use 1 if value is 0) plus amount. Return final integer.",
        _modular_cases(),
        _solve_modular,
        "math",
    ),
    Challenge(
        "math/automaton_counting_expert.md",
        "Expert Automaton Counting",
        "Count constrained binary strings exactly",
        "Count binary strings of exact `length` that start with `prefix`, end with `suffix`, contain exact `ones` one-bits, contain none of listed forbidden substrings, and never contain run longer than `max_run`. Return the exact count as a decimal numeral using digits only. Do not return code, a formula, a coefficient expression, or an unevaluated sum.",
        _automaton_cases(),
        _solve_automaton,
        "math",
    ),
    Challenge(
        "math/constrained_knapsack_expert.md",
        "Expert Constrained Knapsack",
        "Optimize two-capacity selections with dependencies and exclusions",
        "Choose subset of items maximizing total value while weight and volume stay within capacities. Exclusion pairs cannot both be selected. If item appears as dependency-map key, selecting it requires mapped item. On value tie choose lexicographically smallest sorted item-name tuple. Return `value=...;items=A,B,...`.",
        _knapsack_cases(),
        _solve_knapsack,
        "math",
    ),
    Challenge(
        "data_interpretation/windowed_events_expert.md",
        "Expert Windowed Event Aggregation",
        "Aggregate deduplicated account events over overlapping windows",
        "Deduplicate events by `id`, keeping first listed occurrence. For each inclusive `[start,end]` window sum `delta` by account across deduplicated events whose `ts` falls inside window. Return windows in listed order as `start-end:A=...,B=...,C=...` separated by semicolons.",
        _window_cases(),
        _solve_windows,
        "data_interpretation",
    ),
    Challenge(
        "spatial/wrapped_grid_navigation_expert.md",
        "Expert Wrapped Grid Navigation",
        "Track wrapped movement with blocking and visit counts",
        "Track robot on wrapping grid. `x` increases eastward. Either common y-axis convention is accepted: north may decrement `y` (screen coordinates) or increment `y` (Cartesian coordinates), provided cardinal movement remains consistent. `turn` rotates left or right. For `move`, advance one step at time in current direction; if next wrapped cell is blocked, stop remaining steps for that command. Count distinct visited cells including start. Return `x=...;y=...;dir=...;visited=...`.",
        _grid_cases(),
        _solve_grid,
        "spatial",
        alternate_solve=_solve_grid_cartesian,
    ),
    Challenge(
        "instruction_following/checksum_pipeline_expert.md",
        "Expert Checksum Formatting Pipeline",
        "Apply exact alphanumeric transformation and checksum rules",
        "Uppercase text and remove non-alphanumeric characters. For each remaining char at zero-based index i, locate char in `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`, shift index by `offset + 7*i` modulo 36, and encode. Split encoded text into chunks of `chunk` chars, reverse chunk order, then reverse chars within each chunk. Checksum is sum of `(one-based index * base36 value)` modulo 10007 over transformed text. Return `TRANSFORMED|NNNN` with four-digit checksum.",
        _checksum_cases(),
        _solve_checksum,
        "instruction_following",
    ),
    Challenge(
        "code_reading/transaction_trace_expert.md",
        "Expert Transaction Trace",
        "Trace nested transaction commits and rollbacks",
        "Start with initial mapping. Process operations sequentially. `begin` pushes snapshot. `commit` discards top snapshot while keeping current state. `rollback` restores and discards top snapshot. `add`, `set`, and `swap` mutate current state. Return keys sorted as `A=...;B=...`.",
        _transaction_cases(),
        _solve_transactions,
        "code_reading",
    ),
    Challenge(
        "datetime/temporal_reconciliation_expert.md",
        "Expert Temporal Reconciliation",
        "Reconcile offset timestamps into union duration and peak concurrency",
        "Each session start includes explicit UTC offset and duration in minutes. Convert instants correctly. Compute total minutes covered by at least one session and maximum simultaneous active sessions. End instant is not active. Return `busy=...;peak=...`.",
        _temporal_cases(),
        _solve_temporal,
        "datetime",
    ),
    Challenge(
        "reasoning/dependency_scheduler_expert.md",
        "Expert Dependency Scheduler",
        "Simulate deterministic multi-worker dependency scheduling",
        "At time 0 and after completions, assign lexicographically earliest ready unstarted tasks to free workers until none remain. Task ready only when all dependencies completed. Tasks finishing same instant all complete before new assignments. Return makespan and completion order (same-time completions lexicographic) as `makespan=...;order=A,B,...`.",
        _schedule_cases(),
        _solve_schedule,
        "reasoning",
    ),
    Challenge(
        "code_reading/stack_machine_expert.md",
        "Expert Stack Machine Trace",
        "Trace long stack mutation programs",
        "Start with listed stack bottom-to-top. Process tokens sequentially. `push`, `dup`, `swap`, `rot` (a,b,c becomes b,c,a), and `mod` mutate stack. `add`, `mul`, and `xor` pop right then left and push result. Return final stack bottom-to-top comma-separated.",
        _stack_cases(),
        _solve_stack,
        "code_reading",
    ),
    Challenge(
        "reasoning/toroidal_cellular_automaton_expert.md",
        "Expert Toroidal Cellular Automaton",
        "Simulate wrapped cellular automaton generations",
        "Simulate Conway Life for given rounds on toroidal grid: all edges wrap. Live cell survives with 2 or 3 live neighbors; dead cell becomes live with exactly 3. Return final rows joined by `/`, then `|live=N`.",
        _cellular_cases(),
        _solve_cellular,
        "reasoning",
    ),
    Challenge(
        "reasoning/interval_reconciliation_expert.md",
        "Expert Interval Reconciliation",
        "Apply long half-open interval add/remove streams",
        "Maintain set of integer points. For each half-open `[start,end)` operation, `add` includes points and `remove` excludes points. Return canonical sorted maximal half-open intervals joined by commas, then `|length=N` for total included integer points.",
        _interval_cases(),
        _solve_intervals,
        "reasoning",
    ),
) + _xl_challenges()


def render_challenge(challenge: Challenge) -> str:
    lines = [
        "---",
        f"name: {challenge.name}",
        f"description: {challenge.description}",
        "type: qa",
        f"weight: {challenge.weight:.1f}",
        *(
            ["metadata:", "  scoring: exact"]
            if challenge.solve in (_solve_automaton, _solve_cellular)
            else []
        ),
        "---",
        "",
        "# Problem",
        "",
        challenge.instructions,
        "",
        "# Test Cases",
        "",
    ]
    for index, case in enumerate(challenge.cases, 1):
        expected = challenge.solve(case)
        if challenge.alternate_solve is not None:
            expected += f" | {challenge.alternate_solve(case)}"
        lines.extend(
            [
                f"## case_{index}",
                "Process this input:",
                "```json",
                _json(case),
                "```",
                "-->",
                expected,
                "",
            ]
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    mismatches = []
    for challenge in CHALLENGES:
        path = ROOT / "problems" / challenge.path
        expected = render_challenge(challenge)
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                mismatches.append(challenge.path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8")
    if mismatches:
        print("Generated expert challenge drift:")
        for path in mismatches:
            print(f"- {path}")
        return 1
    print(f"{'Checked' if args.check else 'Generated'} {len(CHALLENGES)} expert challenges")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
