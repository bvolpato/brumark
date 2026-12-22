import sqlite3
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from io import StringIO
from itertools import product
from math import comb, lcm
from pathlib import Path

from src.problem_loader import ProblemLoader


PROBLEMS_DIR = Path("problems")
LOADER = ProblemLoader(str(PROBLEMS_DIR))


def _answers(path):
    return [
        str(case.expected_output).strip()
        for case in LOADER.load_problem(PROBLEMS_DIR / path).test_cases
    ]


def test_boolean_model_counting_answers_are_satisfying_assignment_counts():
    constraints = [
        lambda v: (v[0] or v[1])
        and not (v[0] and v[2])
        and ((not v[1]) or v[3])
        and (v[2] != v[3]),
        lambda v: sum(v) == 2 and ((not v[0]) or v[1]) and ((not v[2]) or (not v[3])),
        lambda v: (v[0] != v[1])
        and (v[2] == (v[0] and not v[1]))
        and (v[3] != v[4])
        and ((not v[0]) or v[3]),
        lambda v: sum(v) >= 3
        and (v[0] != v[1])
        and ((not v[2]) or v[3])
        and ((not v[4]) or v[0]),
        lambda v: sum(v) == 3 and all(not (v[i] and v[i + 1]) for i in range(5)),
    ]
    widths = [4, 4, 5, 5, 6]
    calculated = [
        str(sum(predicate(values) for values in product([False, True], repeat=width)))
        for predicate, width in zip(constraints, widths)
    ]
    assert _answers("reasoning/boolean_model_counting_advanced.md") == calculated


def test_event_reconciliation_and_register_machine_answers_are_simulated():
    def reconcile(start, events):
        balance = start
        seen = set()
        applied = {}
        reversed_targets = set()
        for kind, event_id, argument in events:
            if event_id in seen:
                continue
            seen.add(event_id)
            if kind in {"credit", "debit"}:
                delta = argument if kind == "credit" else -argument
                balance += delta
                applied[event_id] = delta
            elif argument in applied and argument not in reversed_targets:
                balance -= applied[argument]
                reversed_targets.add(argument)
        return balance

    ledgers = [
        (
            100,
            [
                ("debit", "a", 30),
                ("credit", "b", 12),
                ("reverse", "c", "a"),
                ("debit", "a", 30),
            ],
        ),
        (
            75,
            [
                ("credit", "p", 40),
                ("debit", "q", 18),
                ("reverse", "r", "p"),
                ("reverse", "s", "p"),
                ("credit", "t", 9),
            ],
        ),
        (
            0,
            [
                ("reverse", "x", "missing"),
                ("debit", "d", 55),
                ("credit", "c", 20),
                ("reverse", "z", "d"),
            ],
        ),
        (
            210,
            [
                ("debit", "m", 35),
                ("debit", "n", 80),
                ("reverse", "r", "n"),
                ("credit", "k", 7),
                ("reverse", "u", "m"),
            ],
        ),
        (
            50,
            [
                ("credit", "a", 100),
                ("debit", "b", 65),
                ("credit", "c", 13),
                ("reverse", "d", "c"),
                ("reverse", "e", "b"),
                ("debit", "f", 22),
            ],
        ),
    ]
    assert _answers("reasoning/event_sourcing_reconciliation.md") == [
        str(reconcile(*ledger)) for ledger in ledgers
    ]

    def machine(a, b, instructions):
        for instruction in instructions:
            if instruction == "A":
                a = (a + b) % 10
            elif instruction == "B":
                b = (a + 2 * b) % 10
            elif instruction == "S":
                a, b = b, a
            else:
                a, b = b, (a - b) % 10
        return f"({a}, {b})"

    programs = [
        (2, 7, "ABSA"),
        (9, 4, "RABS"),
        (3, 8, "BBRSA"),
        (0, 6, "ASRBB"),
        (7, 1, "RSABAR"),
    ]
    assert _answers("reasoning/finite_register_machine.md") == [
        machine(*program) for program in programs
    ]


def test_dependency_paths_and_optimization_answers_are_computed():
    def project_time(durations, dependencies):
        finishes = {}
        remaining = set(durations)
        while remaining:
            for task in list(remaining):
                if all(
                    dependency in finishes for dependency in dependencies.get(task, [])
                ):
                    starts = [finishes[d] for d in dependencies.get(task, [])]
                    finishes[task] = durations[task] + max(starts or [0])
                    remaining.remove(task)
        return max(finishes.values())

    dags = [
        (
            {"A": 4, "B": 3, "C": 5, "D": 2, "E": 4},
            {"C": ["A"], "D": ["A", "B"], "E": ["C", "D"]},
        ),
        (
            {"P": 2, "Q": 7, "R": 3, "S": 4, "T": 2},
            {"R": ["P"], "S": ["P", "Q"], "T": ["R", "S"]},
        ),
        (
            {"A": 6, "B": 2, "C": 4, "D": 5, "E": 3, "F": 1},
            {"C": ["A"], "D": ["A", "B"], "E": ["B"], "F": ["C", "D", "E"]},
        ),
        (
            {"J": 3, "K": 8, "L": 2, "M": 6, "N": 5},
            {"L": ["J"], "M": ["J", "K"], "N": ["L", "M"]},
        ),
        (
            {"U": 5, "V": 4, "W": 6, "X": 2, "Y": 7, "Z": 3},
            {"W": ["U"], "X": ["U", "V"], "Y": ["W"], "Z": ["X", "Y"]},
        ),
    ]
    assert _answers("reasoning/dependency_critical_paths.md") == [
        str(project_time(*dag)) for dag in dags
    ]

    def knapsack(capacity, items):
        values = [0] * (capacity + 1)
        for weight, value in items:
            for current in range(capacity, weight - 1, -1):
                values[current] = max(values[current], values[current - weight] + value)
        return values[capacity]

    instances = [
        (10, [(6, 30), (3, 14), (4, 16), (2, 9)]),
        (15, [(5, 10), (4, 40), (6, 30), (3, 50)]),
        (12, [(2, 7), (3, 9), (5, 14), (6, 18), (7, 20)]),
        (20, [(9, 35), (7, 26), (6, 22), (5, 19), (4, 14)]),
        (11, [(1, 2), (4, 10), (5, 12), (6, 15), (7, 17)]),
    ]
    assert _answers("math/discrete_optimization_advanced.md") == [
        str(knapsack(*instance)) for instance in instances
    ]


def test_number_theory_probability_and_recurrence_answers_are_computed():
    congruences = [
        [(2, 5), (3, 7), (4, 9)],
        [(1, 4), (4, 9), (6, 11)],
        [(5, 8), (7, 9), (9, 11)],
        [(3, 7), (8, 13), (4, 10)],
        [(0, 6), (5, 7), (8, 11)],
        [(11, 12), (7, 13), (2, 5)],
    ]
    crt_answers = []
    for system in congruences:
        period = lcm(*(modulus for _, modulus in system))
        crt_answers.append(
            str(
                next(
                    x
                    for x in range(period)
                    if all(x % modulus == remainder for remainder, modulus in system)
                )
            )
        )
    assert _answers("math/chinese_remainder_advanced.md") == crt_answers

    divisibility = [
        (500, [6, 10, 15]),
        (1000, [4, 9, 25]),
        (750, [7, 11, 13]),
        (1200, [8, 12, 18]),
        (999, [5, 7, 9, 11]),
    ]
    assert _answers("math/inclusion_exclusion_advanced.md") == [
        str(
            sum(
                any(value % divisor == 0 for divisor in divisors)
                for value in range(1, limit + 1)
            )
        )
        for limit, divisors in divisibility
    ]

    selections = [
        (12, 5, 4, 2),
        (15, 6, 5, 0),
        (20, 8, 6, 3),
        (10, 4, 3, 2),
        (18, 7, 5, 4),
    ]
    assert _answers("math/probability_exact_advanced.md") == [
        str(
            Fraction(
                comb(marked, wanted) * comb(total - marked, drawn - wanted),
                comb(total, drawn),
            )
        )
        for total, marked, drawn, wanted in selections
    ]

    recurrences = [
        (2, 5, 3, 2, 97, 12),
        (1, 1, 1, 1, 1000, 20),
        (4, 7, 2, 3, 101, 15),
        (0, 1, 1, 1, 17, 30),
        (6, 2, 4, 1, 113, 10),
    ]
    results = []
    for first, second, p, q, modulus, index in recurrences:
        sequence = [first, second]
        for _ in range(2, index + 1):
            sequence.append((p * sequence[-1] + q * sequence[-2]) % modulus)
        results.append(str(sequence[index]))
    assert _answers("math/recurrence_invariants_advanced.md") == results


def test_python_and_sql_reading_answers_match_real_execution():
    python_problem = LOADER.load_problem(
        PROBLEMS_DIR / "code_reading" / "python_evaluation_order_advanced.md"
    )
    outputs = []
    for case in python_problem.test_cases:
        captured = StringIO()
        with redirect_stdout(captured):
            exec(str(case.input), {})
        outputs.append(captured.getvalue().rstrip("\n"))
    assert [
        str(case.expected_output).strip() for case in python_problem.test_cases
    ] == outputs

    sql_problem = LOADER.load_problem(
        PROBLEMS_DIR / "code_reading" / "sql_window_functions_advanced.md"
    )
    outputs = []
    for case in sql_problem.test_cases:
        source = str(case.input)
        setup, _, select_tail = source.partition("SELECT")
        database = sqlite3.connect(":memory:")
        database.executescript(setup)
        result = database.execute("SELECT" + select_tail).fetchone()[0]
        outputs.append("NULL" if result is None else str(result))
        database.close()
    assert [
        str(case.expected_output).strip() for case in sql_problem.test_cases
    ] == outputs


def test_temporal_spatial_aggregation_and_checksum_answers_are_computed():
    timestamps = [
        ("2027-03-14 01:45", -5, 50),
        ("2028-02-29 23:30", 9.5, 150),
        ("2026-12-31 23:50", -3, 25),
        ("2026-06-30 00:15", 5.75, -95),
        ("2026-01-01 00:05", 14, -20),
    ]
    calculated = []
    for timestamp, offset, minutes in timestamps:
        local = datetime.strptime(timestamp, "%Y-%m-%d %H:%M").replace(
            tzinfo=timezone(timedelta(hours=offset))
        )
        calculated.append(
            (local + timedelta(minutes=minutes))
            .astimezone(timezone.utc)
            .strftime("%Y-%m-%d %H:%M UTC")
        )
    assert _answers("datetime/temporal_boundaries_advanced.md") == calculated

    transforms = [
        ((2, -1), (1, 2, 3, -1, 4, -2)),
        ((-3, 5), (0, -1, 1, 0, 2, 7)),
        ((4, 1), (-1, 0, 0, 1, 6, -3)),
        ((2, 3), (2, 1, -1, 1, 0, 4)),
        ((-1, -2), (1, -2, 2, 1, 3, 5)),
    ]
    affine_answers = []
    for (x, y), (a, b, c, d, e, f) in transforms:
        affine_answers.append(f"({a * x + b * y + e}, {c * x + d * y + f})")
    assert _answers("spatial/affine_transforms_advanced.md") == affine_answers

    streams = [
        [("a", 8), ("b", 5), ("a", 11), ("c", 4), ("b", None)],
        [("p", 20), ("q", 12), ("p", None), ("q", 17), ("r", 9)],
        [("x", 5), ("y", 7), ("x", 3), ("z", 10), ("y", None), ("x", 9)],
        [("a", 100), ("b", -20), ("c", 15), ("a", 80), ("d", 5), ("c", None)],
        [("m", 6), ("n", 14), ("m", None), ("m", 12), ("n", 4), ("o", 9)],
    ]
    aggregate_answers = []
    for stream in streams:
        state = {}
        for key, value in stream:
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        aggregate_answers.append(str(sum(state.values())))
    assert (
        _answers("data_interpretation/event_stream_aggregation_advanced.md")
        == aggregate_answers
    )

    def checksum(text):
        reversed_text = "".join(char for char in text.upper() if char.isalnum())[::-1]
        values = [
            int(char) if char.isdigit() else ord(char) - ord("A") + 10
            for char in reversed_text
        ]
        return f"{reversed_text}-{sum(values) % 97:02d}"

    inputs = ["Ax-19 q", "Model 7B!", "r2 d2 c3po", "Cache-Key_42", "zero/ONE/9"]
    assert _answers("instruction_following/checksum_formatting_advanced.md") == [
        checksum(text) for text in inputs
    ]
