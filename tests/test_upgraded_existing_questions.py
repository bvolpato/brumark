import base64
import codecs
import csv
import json
import re
import string
from collections import Counter, deque
from calendar import isleap, monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush
from io import StringIO
from itertools import combinations, permutations, product
from math import ceil, comb, factorial, floor, gcd, isqrt, lcm, log2, prod, sqrt
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from src.problem_loader import ProblemLoader


PROBLEMS_DIR = Path("problems")
LOADER = ProblemLoader(str(PROBLEMS_DIR))


def _answers(path):
    return [
        str(case.expected_output).strip()
        for case in LOADER.load_problem(PROBLEMS_DIR / path).test_cases
    ]


def _first_answers(path):
    return [answer.splitlines()[0] for answer in _answers(path)]


def _words(value):
    return re.findall(r"[A-Za-z0-9]+", value)


def test_upgraded_modular_arithmetic_answers_are_computed():
    answers = [
        next(
            x
            for x in range(12 * 17 * 19)
            if x % 12 == 5 and x % 17 == 11 and x % 19 == 4
        ),
        pow(987, -1, 2003),
        (pow(7, 222, 1000) + pow(11, 111, 1000)) % 1000,
        next(x for x in range(100) if 14 * x % 100 == 30),
        sum(x * x % 840 == 1 for x in range(840)),
        next(x for x in range(360) if x % 24 == 17 and x % 45 == 8),
        sum(pow(k, 5, 97) for k in range(1, 1001)) % 97,
    ]
    assert _answers("math/modular_arithmetic.md") == [str(value) for value in answers]


def test_upgraded_counting_constraint_answers_are_computed():
    total_anagrams = factorial(11) // (factorial(4) * factorial(4) * factorial(2))
    adjacent_p_anagrams = factorial(10) // (factorial(4) * factorial(4))

    password_count = 0
    for digits in product(range(10), repeat=6):
        if (
            digits[0] != 0
            and digits.count(0) == 2
            and all(digits[index] != digits[index + 1] for index in range(5))
        ):
            password_count += 1

    blocked = {(2, 2), (4, 3), (5, 5)}
    path_counts = {(0, 0): 1}
    for x in range(8):
        for y in range(7):
            if (x, y) == (0, 0):
                continue
            path_counts[(x, y)] = (
                0
                if (x, y) in blocked
                else path_counts.get((x - 1, y), 0) + path_counts.get((x, y - 1), 0)
            )

    divisibility_count = sum(
        sum(value % divisor == 0 for divisor in (4, 6, 9)) == 1
        for value in range(1, 1001)
    )
    handshake_count = comb(12, 2) - 3 * comb(4, 2) - 3
    derangement_count = sum(
        all(permutation[index] != index for index in range(7)) and permutation[0] != 1
        for permutation in permutations(range(7))
    )
    binary_count = sum(
        sum(bits) == 5
        and all(not (bits[index] and bits[index + 1]) for index in range(11))
        and bits[0] != bits[-1]
        for bits in product((0, 1), repeat=12)
    )

    calculated = [
        total_anagrams - adjacent_p_anagrams,
        password_count,
        path_counts[(7, 6)],
        divisibility_count,
        handshake_count,
        derangement_count,
        binary_count,
    ]
    assert _answers("math/counting_constraints.md") == [
        str(value) for value in calculated
    ]


def test_upgraded_resource_allocation_answers_are_computed():
    def knapsack(capacity, items):
        values = [0] * (capacity + 1)
        for weight, value in items:
            for current in range(capacity, weight - 1, -1):
                values[current] = max(values[current], values[current - weight] + value)
        return values[capacity]

    maximum_value = knapsack(
        24, [(9, 24), (8, 22), (7, 19), (6, 17), (5, 13), (4, 11), (3, 8)]
    )

    assignment_costs = [
        [9, 2, 7, 8, 6],
        [6, 4, 3, 7, 5],
        [5, 8, 1, 8, 3],
        [7, 6, 9, 4, 2],
        [8, 5, 2, 6, 7],
    ]
    assignment_minimum = min(
        sum(assignment_costs[worker][task] for worker, task in enumerate(order))
        for order in permutations(range(5))
    )

    items = sorted([9, 8, 8, 7, 7, 6, 6, 5, 4, 4, 3, 3], reverse=True)
    best_bin_count = [len(items)]

    def pack(index, bins):
        if len(bins) >= best_bin_count[0]:
            return
        if index == len(items):
            best_bin_count[0] = len(bins)
            return
        tried_loads = set()
        for bin_index, load in enumerate(bins):
            if load in tried_loads:
                continue
            tried_loads.add(load)
            if load + items[index] <= 15:
                bins[bin_index] += items[index]
                pack(index + 1, bins)
                bins[bin_index] -= items[index]
        bins.append(items[index])
        pack(index + 1, bins)
        bins.pop()

    pack(0, [])

    intervals = [
        (9 * 60, 10 * 60 + 30),
        (9 * 60 + 15, 11 * 60),
        (9 * 60 + 45, 10 * 60 + 15),
        (10 * 60, 12 * 60),
        (10 * 60 + 30, 11 * 60 + 30),
        (11 * 60, 12 * 60 + 30),
        (11 * 60 + 45, 13 * 60),
    ]
    minimum_rooms = max(
        sum(start <= time < end for start, end in intervals)
        for time in {point for interval in intervals for point in interval}
    )

    gains = [(8, 7, 3, 1), (9, 6, 6, 2), (5, 5, 5, 5), (11, 1, 1, 1)]
    allocations = []
    highest_gain = -1
    for units in product(range(5), repeat=4):
        if sum(units) != 8:
            continue
        gain = sum(
            sum(project_gains[:count]) for project_gains, count in zip(gains, units)
        )
        if gain > highest_gain:
            highest_gain = gain
            allocations = [units]
        elif gain == highest_gain:
            allocations.append(units)
    assert allocations == [(2, 3, 2, 1)]

    assert _answers("reasoning/resource_allocation.md") == [
        str(maximum_value),
        str(assignment_minimum),
        str(best_bin_count[0]),
        str(minimum_rooms),
        "P1=$100, P2=$150, P3=$100, P4=$50",
    ]


def test_upgraded_system_solving_answers_are_computed():
    def solve(matrix):
        matrix = [[Fraction(value) for value in row] for row in matrix]
        for column in range(len(matrix)):
            pivot = next(
                row
                for row in range(column, len(matrix))
                if matrix[row][column] != 0
            )
            matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
            pivot_value = matrix[column][column]
            matrix[column] = [value / pivot_value for value in matrix[column]]
            for row in range(len(matrix)):
                if row == column:
                    continue
                scale = matrix[row][column]
                matrix[row] = [
                    value - scale * pivot_entry
                    for value, pivot_entry in zip(matrix[row], matrix[column])
                ]
        return [row[-1] for row in matrix]

    system_1 = solve(
        [
            [7, -3, 2, 31],
            [4, 5, -1, 4],
            [3, 2, 6, 38],
        ]
    )
    tricycles = next(
        tricycles
        for bicycles in range(42)
        for tricycles in range(42)
        for cars in range(42)
        if bicycles + tricycles + cars == 41
        and 2 * bicycles + 3 * tricycles + 4 * cars == 124
        and cars == tricycles - 3
    )
    system_3 = solve(
        [
            [1, 1, 1, 1, 23],
            [2, -1, 3, 1, 19],
            [-1, 4, 1, -2, 9],
            [3, 1, -2, 5, 58],
        ]
    )
    prices = solve(
        [
            [2, 3, 1, Fraction("16.50")],
            [1, 5, 2, Fraction("19.65")],
            [3, 1, 4, Fraction("24.15")],
        ]
    )
    average_speed = Fraction(600, 1) / (
        Fraction(120, 80) + Fraction(180, 60) + Fraction(300, 75)
    )
    fill_time = 1 + Fraction(17, 20) / Fraction(11, 40)

    assert _first_answers("math/system_solving.md") == [
        str(system_1[0]),
        str(tricycles),
        str(system_3[3]),
        f"{float(prices[2]):.2f}",
        str(average_speed),
        str(fill_time),
    ]


def test_upgraded_probability_combinatorics_answers_are_computed():
    a_wins = Fraction(6, 36)
    b_wins = Fraction(10, 36)
    c_wins = Fraction(6, 36)
    b_eventual_win = (1 - a_wins) * b_wins / (
        1 - (1 - a_wins) * (1 - b_wins) * (1 - c_wins)
    )

    exactly_two_pairs = Fraction(
        comb(13, 2) * comb(4, 2) ** 2 * comb(11, 3) * 4**3,
        comb(52, 7),
    )

    dice_outcomes = sum(
        sum(counts) == 12
        and sum(face * count for face, count in enumerate(counts, start=1)) == 42
        for counts in product(range(1, 8), repeat=6)
    )

    @lru_cache
    def count_anagrams(remaining, previous):
        if sum(remaining) == 0:
            return 1
        count = 0
        for index, available in enumerate(remaining):
            if available == 0 or (index in {2, 3} and index == previous):
                continue
            next_remaining = list(remaining)
            next_remaining[index] -= 1
            count += count_anagrams(tuple(next_remaining), index)
        return count

    anagrams_without_adjacent_s_or_p = Fraction(
        count_anagrams((1, 4, 4, 2), -1),
        factorial(11) // (factorial(4) * factorial(4) * factorial(2)),
    )
    exactly_two_aces_given_an_ace = Fraction(
        comb(4, 2) * comb(48, 3),
        comb(52, 5) - comb(48, 5),
    )

    assert _first_answers("math/probability_combinatorics.md") == [
        str(b_eventual_win),
        str(exactly_two_pairs),
        str(dice_outcomes),
        str(anagrams_without_adjacent_s_or_p),
        str(exactly_two_aces_given_an_ace),
    ]


def test_upgraded_numerical_precision_answers_are_computed():
    sensor_bytes = 1536 * 4 * 31 * 24 * 60 * 60
    divisible_by_exactly_one = sum(
        value
        for value in range(1, 5001)
        if (value % 7 == 0) != (value % 11 == 0)
    )
    reservoir_liters = (
        Decimal("12.5") * Decimal("7.2") * Decimal("3.75") * Decimal("0.68") * 1000
    )
    intervals = ((17 * 24 + 3) * 60 + 42) * 60 * 1000 // 125
    sevens = "".join(str(value) for value in range(1, 25001)).count("7")
    modular_product = (2**18 * 3**9 * 5**4) % 1000003

    assert _first_answers("math/numerical_precision.md") == [
        f"{sensor_bytes / 1024**3:.3f}",
        str(divisible_by_exactly_one),
        str(int(reservoir_liters)),
        str(intervals),
        str(sevens),
        str(modular_product),
    ]


def test_upgraded_temporal_sequence_answers_are_computed():
    event_d = datetime(2026, 3, 2) + timedelta(days=17 - 9 + 28 - 11)
    elapsed = timedelta(hours=14, minutes=15)
    gained = timedelta(seconds=int(elapsed.total_seconds() * 7 / (3 * 60)))
    displayed = datetime(2026, 1, 1, 23, 20) + elapsed + gained
    chained_date = datetime(2024, 2, 29) + timedelta(days=400 - 37)
    departure = datetime(2026, 10, 31, 23, 40, tzinfo=ZoneInfo("Asia/Tokyo"))
    arrival = (departure + timedelta(hours=12, minutes=35)).astimezone(
        ZoneInfo("America/Los_Angeles")
    )

    assert _first_answers("reasoning/temporal_sequences.md") == [
        event_d.strftime("%A"),
        displayed.strftime("%I:%M:%S %p").lstrip("0"),
        chained_date.strftime("%Y-%m-%d"),
        arrival.strftime("%Y-%m-%d %H:%M"),
        str(11 - 4 + 19 - 27 + 8),
    ]


def test_upgraded_relational_reasoning_answers_are_computed():
    people = {
        1: ("Alice", 10),
        2: ("Bob", 20),
        3: ("Charlie", 10),
        4: ("Diana", 30),
        5: ("Evan", 20),
        6: ("Farah", 40),
    }
    projects = [
        (100, 1, 10),
        (101, 2, 30),
        (102, 1, 30),
        (103, 3, 20),
        (104, 2, 20),
        (105, 4, 10),
        (106, 1, 40),
        (107, 5, 20),
        (108, 6, 30),
    ]
    outside_department = Counter(
        people[lead_id][0]
        for _, lead_id, department_id in projects
        if people[lead_id][1] != department_id
    )
    join_answer = ", ".join(
        f"{name}={outside_department[name]}" for name in sorted(outside_department)
    )

    friendships = {
        "Alice": {"Bob", "Diana"},
        "Bob": {"Alice", "Charlie", "Eve"},
        "Charlie": {"Bob", "Frank"},
        "Diana": {"Alice", "Eve"},
        "Eve": {"Bob", "Diana", "Grace"},
        "Frank": {"Charlie", "Grace", "Ivan"},
        "Grace": {"Eve", "Frank", "Helen"},
        "Helen": {"Grace", "Ivan"},
        "Ivan": {"Frank", "Helen"},
    }
    queue = deque([("Alice", 0)])
    seen = {"Alice", "Charlie"}
    while queue:
        person, hops = queue.popleft()
        if person == "Ivan":
            minimum_hops = hops
            break
        for friend in friendships[person] - seen:
            seen.add(friend)
            queue.append((friend, hops + 1))

    dependencies = {
        "A": {"B", "C"},
        "B": {"D", "E"},
        "C": {"E", "F"},
        "D": {"G"},
        "E": {"G", "H"},
        "F": {"H"},
        "G": set(),
        "H": {"I"},
        "I": set(),
    }
    all_dependencies = set()
    pending = list(dependencies["A"])
    while pending:
        dependency = pending.pop()
        if dependency not in all_dependencies:
            all_dependencies.add(dependency)
            pending.extend(dependencies[dependency])

    scores = {
        "Alice": [88, 91, 76, 95],
        "Bob": [94, 83, 89, 87],
        "Charlie": [82, 97, 90, 86],
        "Diana": [91, 85, 93, 92],
        "Evan": [96, 78, 94, 89],
    }
    highest_average = max(
        scores,
        key=lambda name: sum(sorted(scores[name])[1:]) / 3,
    )

    bookings = {
        "A": [(9 * 60, 10 * 60 + 30), (13 * 60, 14 * 60)],
        "B": [(10 * 60, 11 * 60), (12 * 60 + 30, 14 * 60 + 30)],
        "C": [(9 * 60 + 30, 11 * 60 + 30), (14 * 60, 15 * 60)],
    }
    available = [
        (room, start)
        for room, busy_intervals in bookings.items()
        for start in range(9 * 60, 15 * 60 + 1, 30)
        if start + 90 <= 16 * 60
        and all(
            start + 90 <= busy_start or start >= busy_end
            for busy_start, busy_end in busy_intervals
        )
    ]
    choices_by_room = Counter(room for room, _ in available)
    busiest_room, busiest_count = choices_by_room.most_common(1)[0]

    assert _first_answers("reasoning/relational_reasoning.md") == [
        join_answer,
        str(minimum_hops),
        ", ".join(sorted(all_dependencies)),
        highest_average,
        f"{len(available)}; Room {busiest_room}={busiest_count}",
    ]


def test_upgraded_error_detection_answers_are_computed():
    arithmetic_value = (1847 - 395) * 7 + 68
    fraction_value = Fraction(5, 6) - Fraction(7, 15) + Fraction(3, 10)
    discounted_price = Decimal("240") * Decimal("1.15") * Decimal("0.85")
    function_value = 3 * (2 * -4 + 5) ** 2 - 1

    assert _first_answers("math/error_detection.md") == [
        f"Step 3, {arithmetic_value}",
        "No error",
        f"Step 2, 20/30 = {fraction_value}",
        f"Step 4, ${discounted_price:.2f}",
        f"Step 3, {function_value}",
    ]


def test_upgraded_reasoning_exact_counting_answers_are_computed():
    phrase_with_r = "counterrevolutionary rearrangements require rigorous rereading"
    long_word = "pneumonoultramicroscopicsilicovolcanoconiosis"
    sentence_with_vowels = (
        "A queueing theorist quietly audited audiovisual sequences overnight"
    )
    sentence_with_e = (
        "Whenever severe weather emerges, experienced engineers recheck every sensor"
    )
    consonant_phrase = "syzygy rhythm cryptography"
    overlapping = "banananananana"
    tokens = (
        "Precision matters: count every whitespace-separated token, including "
        "hyphenated-words and contractions."
    )
    digits = "Batch A-1042 processed 98 items; batch B-70031 rejected 006 and retried 4 times."

    assert _first_answers("reasoning/exact_counting.md") == [
        str(phrase_with_r.count("r")),
        str(len(long_word)),
        str(sum(character.lower() in "aeiou" for character in sentence_with_vowels)),
        str(sentence_with_e.lower().count("e")),
        str(
            sum(
                character.isalpha() and character.lower() not in "aeiouy"
                for character in consonant_phrase
            )
        ),
        str(
            sum(
                overlapping[index : index + 3] == "ana"
                for index in range(len(overlapping) - 2)
            )
        ),
        str(len(tokens.split())),
        str(sum(character.isdigit() for character in digits)),
    ]


def test_upgraded_state_navigation_answers_are_simulated():
    vowels = set("AEIOU")

    def navigate(start, steps):
        position = ord(start) - ord("A")
        for step in range(1, steps + 1):
            current = chr(position + ord("A"))
            if current in vowels:
                position = (position + step) % 26
                if chr(position + ord("A")) in vowels:
                    position = (position + 1) % 26
            elif step % 2 == 0:
                position = (position - 3) % 26
            else:
                position = (position + 2) % 26
        return chr(position + ord("A"))

    instances = [
        ("A", 37),
        ("Z", 52),
        ("E", 29),
        ("M", 44),
        ("O", 63),
        ("U", 81),
    ]
    assert _first_answers("reasoning/advanced_state_machines.md") == [
        navigate(*instance) for instance in instances
    ]


def test_upgraded_nested_conditional_answers_are_simulated():
    a, b, c = 17, 9, 4
    if a > b:
        a -= c
    else:
        b += c
    if (a + b) % 5 == 2:
        c = 2 * c + a
    else:
        c += b
    if c > a:
        b = c - b
    else:
        b = a + c
    x = a * b - c if (a + b + c) % 3 == 0 else c * b - a

    score, level = 0, 1
    for event in (120, 45, -30, 160, 80, -25, 210):
        score += event
        while score >= 75 * level:
            score -= 75 * level
            level += 1

    values = {"w": 12, "x": 7, "y": 19, "z": 4}
    if values["w"] > values["x"]:
        values["w"], values["x"] = values["x"], values["w"]
    if values["y"] > values["z"]:
        values["y"], values["z"] = values["z"], values["y"]
    if values["x"] < values["y"]:
        values["x"], values["y"] = values["y"], values["x"]
    if values["w"] + values["z"] > values["x"]:
        values["w"], values["z"] = values["z"], values["w"]

    collatz_value, collatz_steps = 97, 0
    while collatz_value >= 10:
        collatz_value = (
            collatz_value // 2
            if collatz_value % 2 == 0
            else 3 * collatz_value + 1
        )
        collatz_steps += 1

    traffic_states = (
        ("Green", 42),
        ("Flashing Yellow", 6),
        ("Red", 31),
        ("Green Arrow", 11),
    )
    traffic_offset = 2026 % sum(duration for _, duration in traffic_states)
    for traffic_state, duration in traffic_states:
        if traffic_offset < duration:
            break
        traffic_offset -= duration

    recurrence = 11
    for _ in range(18):
        if recurrence % 3 == 0:
            recurrence = recurrence // 3 + 7
        elif recurrence % 2 == 0:
            recurrence = recurrence // 2 + 5
        else:
            recurrence = 2 * recurrence - 1

    assert _first_answers("reasoning/nested_conditionals.md") == [
        str(x),
        f"({score}, {level})",
        f"({values['w']}, {values['x']}, {values['y']}, {values['z']})",
        str(collatz_steps),
        traffic_state,
        str(recurrence),
    ]


def test_upgraded_linked_list_answers_are_simulated():
    reversed_list = list(range(1, 9))
    reversed_list.reverse()
    del reversed_list[1]
    reversed_list.insert(3, 9)

    edited_list = list("ABCDEFGH")
    del edited_list[5]
    del edited_list[1]
    edited_list.insert(2, "X")
    edited_list = edited_list[-2:] + edited_list[:-2]

    merged_list = sorted([1, 3, 3, 7, 10] + [2, 3, 5, 8, 10, 11])

    next_node = {value: value + 1 for value in range(1, 9)}
    next_node[9] = 4
    slow = fast = 1
    while True:
        slow = next_node[slow]
        fast = next_node[next_node[fast]]
        if slow == fast:
            break

    swapped_list = list(range(1, 10))
    swapped_list = [
        value
        for pair in zip(swapped_list[1::2], swapped_list[::2])
        for value in pair
    ] + swapped_list[8:]
    swapped_list = swapped_list[-3:] + swapped_list[:-3]

    partition_source = [7, 2, 9, 4, 1, 8, 5, 3, 6]
    less_than_five = [value for value in partition_source if value < 5]
    at_least_five = [value for value in partition_source if value >= 5]
    at_least_five.reverse()

    def render(values):
        return " -> ".join(str(value) for value in values)

    assert _first_answers("reasoning/linked_list_simulation.md") == [
        render(reversed_list),
        render(edited_list),
        render(merged_list),
        str(slow),
        render(swapped_list),
        render(less_than_five + at_least_five),
    ]


def test_upgraded_self_referential_counts_are_computed():
    phrase_with_r = (
        "characteristically irregular rearrangements require rigorous "
        "cross-referencing"
    )
    long_word = "electroencephalographically"
    repeated_l = "lllllllllllllllllllllllllllllllllllll"
    phrase_with_s = "statisticians reassess successive sampling assumptions cautiously"
    phrase_with_vowels = "onomatopoeia euphoniously oscillates around unusual ideas"
    phrase_with_n = (
        "nonintervention notwithstanding, announcements continued uninterrupted"
    )
    phrase_with_p = "pepperoni pineapple pizza prompted perplexed participants"
    character_phrase = "count spaces, commas, and periods."
    token_phrase = (
        "Count each whitespace-separated token carefully, including hyphenated-forms "
        "and contractions like don't."
    )
    digit_sequence = "11121131114111151116111171111811119"
    consonant_phrase = "strengths crypts rhythms"
    sequence = "ababababababa"
    uppercase_phrase = "HeLLo WoRLd FrOm HeRe AND NoW"
    distinct_word = "subdermatoglyphic"
    phrase_with_a = "abracadabra banana cabana anagram"

    assert _first_answers("reasoning/self_referential_counting.md") == [
        str(phrase_with_r.count("r")),
        str(len(long_word)),
        str(repeated_l.count("l")),
        str(phrase_with_s.count("s")),
        str(sum(character in "aeiou" for character in phrase_with_vowels)),
        str(phrase_with_n.count("n")),
        str(phrase_with_p.count("p")),
        str(len(character_phrase)),
        str(len(token_phrase.split())),
        str(digit_sequence.count("1")),
        str(
            sum(
                character.isalpha() and character.lower() not in "aeiou"
                for character in consonant_phrase
            )
        ),
        str(
            sum(
                sequence[index : index + 2] == "ab"
                for index in range(len(sequence) - 1)
            )
        ),
        str(sum(character.isupper() for character in uppercase_phrase)),
        str(len(set(distinct_word))),
        str(phrase_with_a.count("a")),
    ]


def test_upgraded_epoch_timestamp_answers_are_computed():
    epoch = datetime(1970, 1, 1, tzinfo=ZoneInfo("UTC"))

    def epoch_ns(value, extra_nanoseconds=0):
        delta = value - epoch
        return (
            (delta.days * 24 * 60 * 60 + delta.seconds) * 1_000_000_000
            + value.microsecond * 1000
            + extra_nanoseconds
        )

    def epoch_ms(value):
        return epoch_ns(value) // 1_000_000

    assert _first_answers("conversions/epoch_timestamps.md") == [
        datetime(1969, 7, 20, 20, 17, 40, 123000, tzinfo=ZoneInfo("UTC")).strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        ).replace(".000Z", ".123Z"),
        datetime(2400, 2, 29, 23, 59, 59, 999000, tzinfo=ZoneInfo("UTC")).strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        ).replace(".000Z", ".999Z"),
        "2000-02-29T12:34:56.123456789Z",
        "1969-12-31T23:59:59.000000001Z",
        str(epoch_ms(datetime(2038, 1, 19, 3, 14, 7, 999000, tzinfo=ZoneInfo("UTC")))),
        str(epoch_ms(datetime(1900, 3, 1, 0, 0, 0, 1000, tzinfo=ZoneInfo("UTC")))),
        str(
            epoch_ns(
                datetime(2262, 4, 11, 23, 47, 16, 854775, tzinfo=ZoneInfo("UTC")),
                807,
            )
        ),
        str(
            epoch_ns(
                datetime(1960, 1, 1, 12, 34, 56, 123456, tzinfo=ZoneInfo("UTC")),
                789,
            )
        ),
    ]


def test_upgraded_assembly_answers_are_computed():
    fibonacci_0, fibonacci_1 = 0, 1
    for _ in range(14):
        fibonacci_0, fibonacci_1 = fibonacci_1, fibonacci_0 + fibonacci_1

    gcd_0, gcd_1 = 1071, 462
    while gcd_1:
        gcd_0, gcd_1 = gcd_1, gcd_0 % gcd_1

    assert _first_answers("code_reading/assembly_tracing.md") == [
        str(((13 * 7 - 4) << 2) ^ 0x5A),
        str(factorial(8)),
        str(fibonacci_0),
        str((((0xB6D & 0x3FF) ^ 0x155) << 2) | 0x003),
        str(gcd_0),
        str(3**9),
    ]


def test_upgraded_complex_state_machine_answers_are_simulated():
    stack_1 = []
    stack_2 = []
    stack_1.append(8)
    stack_1.append(5)
    stack_2.append(11)
    register = stack_1.pop()
    stack_2.append(register)
    register = stack_1.pop()
    register += stack_2.pop()
    stack_1.append(register)
    stack_2.append(4)
    register = stack_2.pop()
    register *= stack_1.pop()
    stack_2.append(register)
    register = stack_2.pop()
    register -= 3

    counter_1, counter_2 = 17, 5
    while counter_1 > 0:
        if counter_1 % 3 == 0:
            counter_2 += 2 * counter_1
        elif counter_1 % 2 == 0:
            counter_2 -= counter_1
        else:
            counter_2 += 1
        counter_1 -= 2

    tape = list("ALGORITHM")
    head = 2
    direction = 1
    for _ in range(24):
        if tape[head] in "AEIOU":
            tape[head] = "X"
            direction *= -1
        else:
            tape[head] = chr((ord(tape[head]) - ord("A") + 1) % 26 + ord("A"))
        head = (head + direction) % len(tape)

    state = "START"
    n = 41
    while state != "DONE":
        if state == "START":
            state = "REDUCE" if n > 20 else "ADJUST"
        elif state == "REDUCE":
            n -= 7
            state = "CHECK"
        elif state == "CHECK":
            if n % 5 == 0:
                state = "DONE"
            elif n > 12:
                state = "REDUCE"
            else:
                state = "ADJUST"
        elif state == "ADJUST":
            n += 3
            state = "CHECK"

    assert _first_answers("reasoning/complex_state_machines.md") == [
        str(register),
        str(counter_2),
        "".join(tape),
        str(n),
    ]


def test_upgraded_anti_memorization_arithmetic_answers_are_computed():
    def is_prime(value):
        return value >= 2 and all(
            value % divisor for divisor in range(2, isqrt(value) + 1)
        )

    assert _first_answers("math/anti_memorization_arithmetic.md") == [
        str(4387 * 8629),
        str(76543 * 32197),
        str(928371 + 182947 + 736295 + 418763),
        str(factorial(13) - factorial(11)),
        str(7**13),
        str(sum(value for value in range(500, 651) if is_prime(value))),
        str(1234 * 5678 * 9),
        str(isqrt(987654321)),
        str(37**7),
        str(gcd(1234567890, 987654321)),
        str(3**22),
        str(97 * 193 * 389),
        str(137**2),
        str(next(value for value in range(1, 20) if factorial(value) == 1307674368000)),
        str(987654321 % 10007),
    ]


def test_upgraded_operator_precedence_answers_are_computed():
    assert _first_answers("math/operator_precedence.md") == [
        str(int(18 / 3 * 3 * 2)),
        str(int((7 - 3) ** 3 / 2**2 + 5 * (6 - 4))),
        str(2 ** (3**2) - 3**3),
        str(int(250 - 7 * 13 + 5**3 - 144 / 12)),
        str(int(((18 / 3) + (2**4 - 7)) * 5)),
        str(floor(17.9 / 3) + ceil(8.01) * 2),
        str(abs(-17 + 5) * abs(3 - 11) - 2**5),
        str(int(240 / 6 / 5 * 7 / 2)),
        str(3 ** (2**3) % 1000),
        str(ceil(sqrt(200)) + floor(sqrt(999))),
        str((17 % 5) ** 4 + (29 % 6) ** 3),
        str(int(factorial(6) / (factorial(3) * factorial(2)) + 2**5)),
    ]


def test_upgraded_reverse_reasoning_answers_are_unique():
    four_digit_candidates = [
        value
        for value in range(4000, 5000)
        if value % 37 == 0
        and sum(map(int, str(value))) == 24
        and int(str(value)[-2]) == 2 * int(str(value)[-1])
    ]
    three_digit_candidates = [
        value
        for value in range(100, 1000)
        if sum(map(int, str(value))) == 16
        and int(str(value)[::-1]) - value == 396
        and str(value)[0] == str(value)[1]
    ]
    consecutive_five = next(
        values
        for values in (
            tuple(range(start, start + 5))
            for start in range(1, 30)
        )
        if prod(values) == 742560
    )

    assert four_digit_candidates == [4884]
    assert three_digit_candidates == [448]
    assert _first_answers("math/reverse_reasoning.md") == [
        str(isqrt(12321)),
        str(next(value for value in range(1, 100) if value * (value - 1) == 1560)),
        str(four_digit_candidates[0]),
        str(max(value for value in range(1, 73) if value * (73 - value) == 1302)),
        str(
            max(
                value
                for value in range(1, 62)
                if value * (61 - value) == 888
            )
        ),
        str(min((42, 44, 46, 48, 50))),
        str(three_digit_candidates[0]),
        str(max(consecutive_five)),
        str(int(Fraction(7, Fraction(1, 72) + Fraction(1, 54)))),
        str(
            int(
                (Decimal("241.50") - Decimal("12"))
                / Decimal("1.08")
                / Decimal("0.85")
            )
        ),
    ]


def test_upgraded_recursive_text_answers_are_computed():
    first = "ALGORITHMS"[::-1]
    first = first[2:-1] + "ZX"

    second = "ABCDEFGHIJKLMN"[::2][::-1]

    third = "programmatic".replace("a", "@").replace("m", "M")
    third = third[-4:] + third[:-4]

    fourth = "".join(dict.fromkeys("MISSISSIPPI"))[::-1]

    fifth = "instrumentation".upper()[1::3][::-1]

    sixth = "abcdefghijk"
    sixth = (
        "".join(second + first for first, second in zip(sixth[::2], sixth[1::2]))
        + sixth[-1]
    )
    sixth = sixth[3:] + sixth[:3]

    seventh = "1234567890"
    midpoint = len(seventh) // 2
    seventh = seventh[:midpoint][::-1] + seventh[midpoint:][::-1]
    seventh = seventh[2:] + seventh[:2]

    counts = Counter("CHARACTERISTICALLY")
    eighth = " ".join(f"{letter}:{counts[letter]}" for letter in sorted(counts))

    ninth = "abcdefghijklmnop"
    ninth = ninth[-11:] + ninth[:-11]
    ninth = "".join(character for character in ninth if character not in "aeiou")

    tenth = "".join(sorted(set("BENEVOLENTLY"), reverse=True))

    assert _first_answers("string_manipulation/recursive_ops.md") == [
        first,
        second,
        third,
        fourth,
        fifth,
        sixth,
        seventh,
        eighth,
        ninth,
        tenth,
    ]


def test_upgraded_grid_counting_answers_are_computed():
    blocked_points = {(2, 2), (4, 3), (7, 5), (9, 6), (10, 8)}
    path_counts = {(0, 0): 1}
    for x in range(13):
        for y in range(10):
            if (x, y) == (0, 0):
                continue
            path_counts[(x, y)] = (
                0
                if (x, y) in blocked_points
                else path_counts.get((x - 1, y), 0) + path_counts.get((x, y - 1), 0)
            )

    area_twelve_rectangles = sum(
        (12 - width + 1) * (12 - height + 1)
        for width in range(1, 13)
        for height in range(1, 13)
        if width * height == 12
    )
    knight_moves = 2 * ((10 - 1) * (12 - 2) + (10 - 2) * (12 - 1))

    assert _first_answers("spatial/grid_counting.md") == [
        str(comb(9, 2) * comb(7, 2)),
        str(17 * 23),
        str(sum((12 - size + 1) * (9 - size + 1) for size in range(1, 10))),
        str(path_counts[(12, 9)]),
        str(9 * 10 + 8 * 11),
        str(area_twelve_rectangles),
        str(knight_moves),
        str(comb(12 * 9, 2)),
        str((14 - 3 + 1) * (17 - 3 + 1)),
        str(13 * 11 * 9 - (13 - 2) * (11 - 2) * (9 - 2)),
    ]


def test_upgraded_ascii_digit_answers_match_rendered_values():
    patterns = {
        "0": ("***", "* *", "* *", "* *", "***"),
        "1": ("  *", "  *", "  *", "  *", "  *"),
        "2": ("***", "  *", "***", "*  ", "***"),
        "3": ("***", "  *", "***", "  *", "***"),
        "4": ("* *", "* *", "***", "  *", "  *"),
        "5": ("***", "*  ", "***", "  *", "***"),
        "6": ("***", "*  ", "***", "* *", "***"),
        "7": ("***", "  *", "  *", "  *", "  *"),
        "8": ("***", "* *", "***", "* *", "***"),
        "9": ("***", "* *", "***", "  *", "***"),
    }

    def render(number):
        return "\n".join(
            "  ".join(patterns[digit][row] for digit in str(number)).rstrip()
            for row in range(5)
        )

    problem = LOADER.load_problem(PROBLEMS_DIR / "reasoning/ascii_digit_recognition.md")
    assert "top-to-bottom order as a comma-separated list" in problem.problem_text
    assert [case.input for case in problem.test_cases] == [
        render(90817),
        render(64203),
        f"{render(381)}\n\n{render(726)}",
        render(5904),
        render(80868),
        render(64203),
        render(17029),
    ]
    assert _first_answers("reasoning/ascii_digit_recognition.md") == [
        "90817",
        "64203",
        "381,726",
        "5904",
        "80868",
        "64203",
        "17029",
    ]


def test_upgraded_red_herring_answers_are_computed():
    train_a_head_start = Fraction(30, 60) * 72
    remaining_train_distance = 351 - train_a_head_start
    closing_speed = 72 + 54
    meeting_delay = remaining_train_distance / closing_speed
    meeting = datetime(2026, 1, 1, 14, 30) + timedelta(
        seconds=float(meeting_delay * 60 * 60)
    )

    assert _first_answers("reasoning/red_herring_word_problems.md") == [
        str(18 * (240 - 75) + 12 * (180 - 55)),
        str(18 / 60 * 7.5 + 12 / 60 * 6),
        str((46 - 3) * 8 + (31 + 2) * 8 + 22 * 6),
        str(14 + 14 + 12 + 12 + 10 - 7),
        meeting.strftime("%-I:%M %p"),
        datetime(2026, 1, 1, 7, 0).__add__(timedelta(hours=3)).strftime("%-I:%M %p"),
        str(28 * 19 - 2 * 28),
        datetime(2026, 1, 1, 8, 20).__add__(
            timedelta(hours=5, minutes=30 + 45 + 3 * 60 + 45)
        ).strftime("%-I:%M %p"),
        str(40 - (22 + 19 + 17 - 9 - 8 - 7 + 3)),
        str((2400 - 275) // 165),
    ]


def test_upgraded_negation_constraint_answers_are_filtered():
    def no_repeated_letters(value):
        letters = [character for character in value.lower() if character.isalpha()]
        return len(letters) == len(set(letters))

    fruits = ["banana", "kiwi", "lemon", "plum", "fig", "pear", "lime", "melon", "olive"]
    states = ["Idaho", "Iowa", "Kansas", "Maine", "Ohio", "Oregon", "Texas", "Utah"]
    coastal_or_gulf_states = {"Maine", "Oregon", "Texas"}
    words = ["bright", "coding", "friend", "during", "little", "flight", "sprint", "rhythm"]
    prime_candidates = [53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
    china_bordering = {"Mongolia", "Nepal", "Pakistan"}
    countries = [
        "Indonesia",
        "Japan",
        "Mongolia",
        "Nepal",
        "Pakistan",
        "Philippines",
        "Thailand",
        "Turkey",
        "Yemen",
    ]
    divisibility_candidates = [
        49, 51, 53, 55, 57, 59, 61, 63, 65, 67, 71, 75, 77, 81, 83, 85, 87,
        89, 91, 95, 97, 101, 105, 109, 113, 119,
    ]
    all_vowels = ["abstemious", "authorized", "education", "facetious", "sequoia", "tenacious"]
    identifiers = ["_admin", "api3", "cache_v2", "report", "stable-id", "temp_tmp", "worker"]
    vowel_free = ["crypt", "little", "myth", "queue", "rhythm", "sky"]
    first_half = ["blacked", "checked", "claimed", "climbed", "defaced", "glimmer"]
    elements = [
        ("Carbon", "C"),
        ("Gold", "Au"),
        ("Iron", "Fe"),
        ("Lead", "Pb"),
        ("Oxygen", "O"),
        ("Silver", "Ag"),
        ("Sodium", "Na"),
    ]
    country_names = ["Belgium", "Benin", "Mexico", "Niger", "Peru", "Togo", "Turkey", "Yemen"]

    answers = [
        sorted(
            fruit
            for fruit in fruits
            if "a" not in fruit and no_repeated_letters(fruit) and len(fruit) == 4
        ),
        sorted(
            state
            for state in states
            if state not in coastal_or_gulf_states
            and "e" not in state.lower()
            and len(state) == 4
        ),
        sorted(
            word
            for word in words
            if len(word) == 6
            and no_repeated_letters(word)
            and "a" not in word
            and "e" not in word
        ),
        [
            value
            for value in prime_candidates
            if value >= 60 and "7" not in str(value)
        ],
        sorted(
            country
            for country in countries
            if country not in china_bordering and "a" not in country.lower()
        ),
        [
            value
            for value in divisibility_candidates
            if all(value % divisor for divisor in (2, 3, 5))
        ],
        sorted(
            word
            for word in all_vowels
            if all(word.count(vowel) == 1 for vowel in "aeiou")
            and no_repeated_letters("".join(character for character in word if character not in "aeiou"))
        ),
        sorted(
            identifier
            for identifier in identifiers
            if not identifier.startswith("_")
            and not any(character.isdigit() for character in identifier)
            and not identifier.endswith("_tmp")
        ),
        sorted(
            word
            for word in vowel_free
            if len(word) >= 4
            and not any(vowel in word for vowel in "aeiou")
            and no_repeated_letters(word)
        ),
        sorted(
            word
            for word in first_half
            if len(word) == 7
            and no_repeated_letters(word)
            and all(character <= "m" for character in word)
        ),
        sorted(name for name, symbol in elements if name[0] != symbol[0]),
        sorted(
            country
            for country in country_names
            if "a" not in country.lower() and no_repeated_letters(country)
        ),
    ]

    assert _first_answers("reasoning/negation_constraints.md") == [
        ", ".join(str(value) for value in answer) for answer in answers
    ]


def test_upgraded_multi_constraint_answers_are_filtered():
    words = ["bark", "book", "cold", "lamp", "moon", "play", "tree"]
    selected_words = sorted(
        word
        for word in words
        if len(word) == 4
        and sum(vowel in word for vowel in "aeiou") == 1
        and len(set(word)) == len(word)
        and word[0] < "m"
    )
    transformed = "".join(
        character for character in "constraint".upper() if character not in "AEIOU"
    )[::-1]
    prime_subset = next(
        values
        for values in combinations((2, 3, 5, 7, 11, 13, 17, 19, 23, 29), 5)
        if sum(values) == 43
    )
    filtered_words = sorted(
        word
        for word in ["amber", "cobalt", "ivory", "olive", "umber", "cyan", "gold"]
        if "e" not in word and word[0] not in "aeiou" and len(word) >= 4
    )
    countries = sorted(
        (
            country.upper()
            for country in [
                "Chile", "China", "Egypt", "Ghana", "India", "Italy", "Japan",
                "Kenya", "Libya", "Nepal", "Qatar", "Spain",
            ]
            if len(country) == 5
            and len(set(country.lower())) == len(country)
            and "a" not in country.lower()
        ),
        reverse=True,
    )

    assert _first_answers("instruction_following/multi_constraint.md") == [
        "|".join(word.upper() for word in selected_words),
        f"[{transformed}]",
        "+".join(str(value) for value in prime_subset),
        "/".join(filtered_words),
        ";".join(countries),
    ]


def test_upgraded_novel_logic_answers_are_computed():
    task_orders = []
    for order in permutations("ABCDEF"):
        positions = {task: order.index(task) for task in order}
        if (
            positions["C"] == positions["A"] + 1
            and positions["F"] < positions["A"]
            and positions["B"] > positions["C"]
            and positions["D"] + 1 == positions["E"]
            and positions["B"] < positions["D"]
        ):
            task_orders.append(order)

    elapsed = timedelta(hours=38, minutes=30)
    clock_loss = timedelta(seconds=int(elapsed.total_seconds() / (7 * 60) * 11))
    clock_display = datetime(2026, 1, 2, 23, 15) + elapsed - clock_loss

    nominal_coin_weight = sum(range(1, 9)) * 12
    lighter_bag = nominal_coin_weight - 427

    crossing_times = (1, 3, 6, 8, 12)
    initial_bridge_state = ((1 << len(crossing_times)) - 1, True)
    queue = [(0, initial_bridge_state)]
    distances = {initial_bridge_state: 0}
    while queue:
        distance, (left_mask, torch_on_left) = heappop(queue)
        if distance != distances[(left_mask, torch_on_left)]:
            continue
        if left_mask == 0:
            minimum_bridge_time = distance
            break
        people_on_torch_side = [
            index
            for index in range(len(crossing_times))
            if bool(left_mask & (1 << index)) == torch_on_left
        ]
        crossings = [(index,) for index in people_on_torch_side]
        crossings += list(combinations(people_on_torch_side, 2))
        for crossing in crossings:
            next_mask = left_mask
            for person in crossing:
                next_mask ^= 1 << person
            next_state = (next_mask, not torch_on_left)
            next_distance = distance + max(crossing_times[person] for person in crossing)
            if next_distance < distances.get(next_state, 10**9):
                distances[next_state] = next_distance
                heappush(queue, (next_distance, next_state))

    registers = (2, 5, 7)
    for _ in range(11):
        a, b, c = registers
        registers = ((b + c) % 17, (a + 2 * c) % 17, (a + b + c) % 17)

    truth_solutions = []
    for values in product((False, True), repeat=5):
        a, b, c, d, e = values
        statements = (not b, c == d, (a + e) == 1, a, b != d)
        if values == statements:
            truth_solutions.append(values)

    runner_orders = []
    for order in permutations("JKLMN"):
        positions = {runner: order.index(runner) for runner in order}
        if (
            positions["K"] == positions["J"] + 1
            and positions["M"] < positions["J"]
            and positions["N"] not in {0, 4}
            and positions["L"] > positions["N"]
            and abs(positions["M"] - positions["N"]) == 3
        ):
            runner_orders.append(order)

    month_collision = 1 - Fraction(12 * 11 * 10 * 9 * 8, 12**5)

    assert task_orders == [tuple("FACBDE")]
    assert truth_solutions == [(True, False, False, True, True)]
    assert runner_orders == [tuple("MJKNL")]
    assert _first_answers("reasoning/novel_logic_puzzles.md") == [
        ", ".join(task_orders[0]),
        clock_display.strftime("%A %-I:%M:%S %p"),
        f"Bag {lighter_bag}",
        str((243 - 1) // (3 - 1)),
        str(minimum_bridge_time),
        f"({registers[0]}, {registers[1]}, {registers[2]})",
        ", ".join(
            name
            for name, truthful in zip("ABCDE", truth_solutions[0])
            if truthful
        ),
        ", ".join(runner_orders[0]),
        str(int((420 + 180) / (72 / 3.6) + 45 + (300 + 180) / (54 / 3.6))),
        str(month_collision),
    ]


def test_upgraded_false_premise_answers_mix_rejections_and_computations():
    utf8_bytes = len("caf\u00e9".encode())
    equal_distance_average = Fraction(2, Fraction(1, 60) + Fraction(1, 40))
    next_new_year = (datetime(2024, 1, 1) + timedelta(days=366)).strftime("%A")

    assert _first_answers("reasoning/false_premise_detection.md") == [
        "The premise is false: 2 is an even prime. The least odd prime is 3.",
        "The premise is false: COUNT(value) ignores NULL, so the result is 2, 3.",
        "The premise is false: century years must be divisible by 400, so February 1900 had 28 days.",
        f"The premise is false: equal-distance average speed is the harmonic mean, {equal_distance_average} km/h.",
        f"The premise is false: `cafe` with an acute accent uses {utf8_bytes} UTF-8 bytes.",
        str(31 - 1),
        str(52 // 4),
        "The premise is false: probabilities summing above 1 require some overlap; they do not prevent overlap.",
        next_new_year,
        "The premise is false: correlation alone does not establish that either variable causes the other.",
    ]


def test_upgraded_multi_digit_arithmetic_answers_are_computed():
    assert _first_answers("math/multi_digit_arithmetic.md") == [
        str(43879 * 86291),
        str(7654321 * 3219),
        str(987654321 // 12345),
        str(456789 * 89123),
        str(123456789 % 10007),
        str(2**37),
        str(19**9),
        str(99991 * 99989),
        str(11111111 * 81),
        str(876543210 - 398765432),
        str(234567 * 6789),
        str(10**12 % 97),
        str(987654321987654321 % 1000003),
        str(97 * 193 * 389),
        str(99999**2),
    ]


def test_upgraded_working_memory_answers_are_simulated():
    alice, bob, carol = 12, 7, 4
    alice -= 5
    bob += 5
    bob -= 3
    carol += 3
    carol -= 6
    alice += 6
    alice -= 2
    bob -= 4
    alice += 4
    carol -= 1

    a, b, c, d = 2, 5, 7, 11
    a += b
    b += c
    c = c + d - a
    d = d + b - c
    a += d

    first_train_head_start = Fraction(75, 60) * 72
    train_meeting_delay = Fraction(522 - first_train_head_start, 72 + 90)
    train_meeting = datetime(2026, 1, 1, 9, 15) + timedelta(
        seconds=float(train_meeting_delay * 60 * 60)
    )

    line = list("ABCDEFG")
    line[1], line[5] = line[5], line[1]
    line.insert(0, line.pop(4))
    line = line[-2:] + line[:-2]
    del line[3]
    line.insert(2, "H")

    x = 137
    x -= 29
    x *= 3
    x += 54
    x //= 6
    x *= 5
    x -= 17

    charge = (
        (Decimal("4.75") * 3 + Decimal("2.40") * 5 + Decimal("7.25") * 2)
        * Decimal("0.85")
        * Decimal("1.08")
    )

    sequence = [3, 8]
    for _ in range(2, 15):
        sequence.append((2 * sequence[-1] + sequence[-2]) % 1000)

    score = 12
    for roll in (5, 2, 6, 3, 4, 1):
        if roll > 4:
            score += 3 * roll
        elif roll % 2 == 0:
            score *= 2
        else:
            score -= roll

    red_ball_box = 2
    for first, second in ((2, 7), (1, 4), (7, 5), (5, 8), (3, 6), (8, 1)):
        if red_ball_box == first:
            red_ball_box = second
        elif red_ball_box == second:
            red_ball_box = first

    first_matrix = ((2, 1, 3), (0, 4, 5), (7, 2, 1))
    second_matrix = ((1, 2, 0), (3, 1, 4), (2, 5, 6))
    product_matrix = [
        [
            sum(first_matrix[row][index] * second_matrix[index][column] for index in range(3))
            for column in range(3)
        ]
        for row in range(3)
    ]

    transformed = "INSTRUMENT"[::-1].lower()[2:].replace("n", "N")
    transformed = transformed[-3:] + transformed[:-3] + "!"

    tournament = [16, 2, 3, 4, 5, 6, 7, 8]
    while len(tournament) > 1:
        tournament = [
            min(tournament[index], tournament[index + 1])
            for index in range(0, len(tournament), 2)
        ]

    assert _first_answers("reasoning/working_memory.md") == [
        f"({alice}, {bob}, {carol})",
        str(a + b + c + d),
        train_meeting.strftime("%-I:%M %p"),
        ", ".join(line),
        str(x),
        f"${charge:.2f}",
        str(sequence[-1]),
        str(score),
        str(red_ball_box),
        str(product_matrix[1][2]),
        transformed,
        str(tournament[0]),
    ]


def test_upgraded_state_machine_tracing_answers_are_simulated():
    bubble_values = [9, 4, 7, 1, 8, 2, 6, 3, 5]
    for _ in range(2):
        for index in range(len(bubble_values) - 1):
            if bubble_values[index] > bubble_values[index + 1]:
                bubble_values[index], bubble_values[index + 1] = (
                    bubble_values[index + 1],
                    bubble_values[index],
                )

    stack = []
    for operation in (
        ("push", 4),
        ("push", 7),
        ("push", 1),
        ("pop",),
        ("push", 9),
        ("push", 3),
        ("pop",),
        ("push", 8),
        ("pop",),
        ("push", 2),
        ("pop",),
    ):
        if operation[0] == "push":
            stack.append(operation[1])
        else:
            stack.pop()

    queue = deque()
    for operation in (
        ("enqueue", "A"),
        ("enqueue", "B"),
        ("enqueue", "C"),
        ("dequeue",),
        ("enqueue", "D"),
        ("dequeue",),
        ("enqueue", "E"),
        ("enqueue", "F"),
        ("dequeue",),
        ("enqueue", "G"),
        ("dequeue",),
    ):
        if operation[0] == "enqueue":
            queue.append(operation[1])
        else:
            queue.popleft()

    class Node:
        def __init__(self, value):
            self.value = value
            self.left = None
            self.right = None

    root = None
    for value in (12, 5, 18, 2, 9, 15, 19, 7, 11, 14, 16):
        if root is None:
            root = Node(value)
            continue
        node = root
        while True:
            branch = "left" if value < node.value else "right"
            next_node = getattr(node, branch)
            if next_node is None:
                setattr(node, branch, Node(value))
                break
            node = next_node

    def preorder(node):
        if node is None:
            return []
        return [node.value] + preorder(node.left) + preorder(node.right)

    characters = list("ABCDEFGHIJ")
    characters[0], characters[9] = characters[9], characters[0]
    characters[2], characters[7] = characters[7], characters[2]
    characters.reverse()
    characters = characters[3:] + characters[:3]

    bucket_counts = Counter(
        key % 11 for key in (10, 21, 32, 43, 54, 65, 76, 18, 29, 40, 51)
    )
    busiest_bucket, busiest_bucket_count = bucket_counts.most_common(1)[0]

    register = 7
    register *= 4
    register += 18
    register -= 9
    register *= 3
    register //= 5
    register += 11
    register %= 17

    matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    transposed = [list(row) for row in zip(*matrix)]
    multiplier = [[2, 1, 0], [1, 3, 1], [0, 1, 2]]
    multiplied = [
        [transposed[row][column] * multiplier[row][column] for column in range(3)]
        for row in range(3)
    ]
    rotated = [list(row) for row in zip(*multiplied[::-1])]

    turing_rules = {
        ("A", "0"): ("1", 1, "B"),
        ("A", "1"): ("0", 1, "A"),
        ("B", "0"): ("1", -1, "A"),
        ("B", "1"): ("0", 1, "C"),
        ("C", "0"): ("1", 1, "C"),
        ("C", "1"): ("1", 1, "HALT"),
    }
    tape = list("000101")
    head = 0
    state = "A"
    while state != "HALT":
        tape[head], movement, state = turing_rules[(state, tape[head])]
        head += movement

    heap = [1, 4, 3, 8, 9, 7, 6, 15, 12]
    for value in (2, 5, 0):
        heappush(heap, value)

    a, b = 2, 3
    for _ in range(10):
        a, b = b, a + 2 * b

    assert _first_answers("reasoning/state_machine_tracing.md") == [
        str(bubble_values),
        str(stack),
        f"[{', '.join(queue)}]",
        ", ".join(str(value) for value in preorder(root)),
        "".join(characters),
        f"{busiest_bucket}={busiest_bucket_count}",
        str(register),
        codecs.encode("State Machines Rotate Carefully", "rot_13"),
        str(rotated).replace(" ", ""),
        "".join(tape),
        str(heap).replace(" ", ""),
        f"({a}, {b})",
    ]


def test_upgraded_base_conversion_answers_are_computed():
    assert _first_answers("math/base_conversions.md") == [
        str(int("1101011010111", 2)),
        f"{123456:b}",
        str(int("DEADBEEF", 16)),
        f"{1048575:X}",
        f"{int('10110101101', 2) + int('11001110111', 2):b}",
        str(int("7654321", 8)),
        f"{123456:o}",
        f"{0xBEEF + 0xCAFE:X}",
        f"{int('101101111000111100001111', 2):X}",
        f"{65535:b}",
        f"{int('101101', 2) * int('11011', 2):b}",
        f"{0xC0FFEE:024b}",
        str(0x1A3 + 0xB7F + 0xC05),
        f"{999999:o}",
        f"{int('11011110101011011011111011101111', 2):X}",
    ]


def test_upgraded_bit_manipulation_answers_are_computed():
    clear_twice = 0b11101000
    clear_twice &= clear_twice - 1
    clear_twice &= clear_twice - 1

    assert _first_answers("math/bit_manipulation.md") == [
        str(0xB6D & 0x7F3),
        str(0xB6D | 0x7F3),
        str(0xB6D ^ 0x7F3),
        str((~0x035) & 0xFFF),
        str(0x2D << 7),
        str(0xFEDC >> 5),
        str((0xF0F0F00F).bit_count()),
        f"{0b110101101 & 0b101111011:b}",
        f"{0b110101101 | 0b101111011:b}",
        str(min((2**exponent for exponent in range(30)), key=lambda value: abs(value - 123456))),
        str((1 << 18) | (1 << 7) | (1 << 2)),
        "Yes" if 786432 & (786432 - 1) == 0 else "No",
        f"0x{0xDEADBEEF & 0x00FF0F0F:X}",
        str(45 ^ (1 << 0) ^ (1 << 3) ^ (1 << 5)),
        str(clear_twice),
    ]


def test_upgraded_adversarial_puzzle_answers_are_computed():
    token_box = 4
    for first, second in ((4, 9), (2, 7), (9, 1), (1, 6), (6, 3), (8, 5)):
        if token_box == first:
            token_box = second
        elif token_box == second:
            token_box = first

    line = list("ABCDEFGH")
    line.insert(0, line.pop(line.index("F")))
    line[2], line[6] = line[6], line[2]
    line = line[-3:] + line[:-3]
    del line[4]

    problem = LOADER.load_problem(PROBLEMS_DIR / "reasoning/adversarial_puzzles.md")
    assert "zero-based indices 2 and 6" in problem.test_cases[11].input
    assert "zero-based index 4" in problem.test_cases[11].input

    assert _first_answers("reasoning/adversarial_puzzles.md") == [
        str("an adaptable analyst audits anomalous data".count("a")),
        str("".join(str(value) for value in range(1, 50001)).count("7")),
        f"${(Decimal('3.70') - Decimal('2.90')) / 2:.2f}",
        str(int(Fraction(210, 35 * Fraction(21, 7 * 9)))),
        str(20 - 2),
        str(60 - (35 + 28 - 17)),
        str(token_box),
        str(12 * (7 - 2)),
        str(9),
        str(sum((15 - size + 1) * (12 - size + 1) for size in range(1, 13))),
        str(5 * (4 - 1) + 1),
        ", ".join(line),
        (datetime(2024, 2, 27) + timedelta(days=1000)).strftime("%Y-%m-%d"),
        "4 hours 30 minutes",
        str(((int("10110", 2) + 13) % 32) ^ int("00111", 2)),
    ]


def test_upgraded_edge_case_answers_are_computed():
    matrix = ((3, 7, 2), (5, 1, 4), (6, 8, 9))
    determinant = (
        matrix[0][0] * (matrix[1][1] * matrix[2][2] - matrix[1][2] * matrix[2][1])
        - matrix[0][1] * (matrix[1][0] * matrix[2][2] - matrix[1][2] * matrix[2][0])
        + matrix[0][2] * (matrix[1][0] * matrix[2][1] - matrix[1][1] * matrix[2][0])
    )

    assert _first_answers("reasoning/edge_cases.md") == [
        str(divmod(-17, 5)),
        str(sum(range(-137, 285))),
        str(round(2.675, 2)),
        str(sum(factorial(value) for value in range(9))),
        str("".join(str(value) for value in range(1, 5001)).count("7")),
        str(list(range(10))[8:1:-2]),
        (datetime(2000, 2, 29) + timedelta(days=4 * 365)).strftime("%Y-%m-%d"),
        str(lcm(*range(1, 16))),
        str(Fraction(5, 11)),
        "-1",
        "2e^e",
        str(floor(log2(10**9))),
        str((19 - 2) * 180),
        str(determinant),
        str(11),
    ]


def test_upgraded_cipher_decode_answers_are_computed():
    def caesar(value, shift):
        result = []
        for character in value:
            if character.isalpha():
                base = ord("A") if character.isupper() else ord("a")
                result.append(chr((ord(character) - base - shift) % 26 + base))
            else:
                result.append(character)
        return "".join(result)

    def atbash(value):
        result = []
        for character in value:
            if character.isupper():
                result.append(chr(ord("Z") - (ord(character) - ord("A"))))
            elif character.islower():
                result.append(chr(ord("z") - (ord(character) - ord("a"))))
            else:
                result.append(character)
        return "".join(result)

    encoded_vowels = "eiouaEIOUA"
    plain_vowels = "aeiouAEIOU"
    reverse_vowels = str.maketrans(encoded_vowels, plain_vowels)
    morse = {
        "-..": "D",
        ".": "E",
        "-...": "B",
        "..-": "U",
        "--.": "G",
    }
    position_encoded = "WGFXTX"
    position_decoded = "".join(
        chr((ord(character) - ord("A") - index) % 26 + ord("A"))
        for index, character in enumerate(position_encoded, start=1)
    )
    numeric = "19-20-1-20-5-/-13-1-3-8-9-14-5"
    numeric_decoded = "".join(
        " " if token == "/" else string.ascii_uppercase[int(token) - 1]
        for token in numeric.split("-")
    )

    assert _first_answers("reasoning/cipher_decode.md") == [
        caesar("DELEP ECLNVTYR", 11),
        codecs.decode("Pbzcyrk ernfbavat jvaf", "rot_13"),
        atbash("YLFMWZIB XZHV"),
        "Otiretovi Apdeti".translate(reverse_vowels),
        "SxExQxUxExNxTxIxAxL".replace("x", ""),
        caesar("VEHVD WKBYM", 19),
        " ".join(word[::-1] for word in "gnicart etats luferac".split()[::-1]),
        "".join(morse[token] for token in "-.. . -... ..- --.".split()),
        position_decoded,
        numeric_decoded,
        "".join(word[0] for word in "Logic Often Guides Iterative Checks".split()),
        caesar("LAHAVY", 7)[::-1],
    ]


def test_upgraded_operational_exact_counting_answers_are_computed():
    parenthesis_balance = 0
    zero_balances = 0
    for character in "(()())())(()(()))()(()())":
        parenthesis_balance += 1 if character == "(" else -1
        zero_balances += parenthesis_balance == 0

    left, right = "abracadabra_mississippi", "barbarian_imprecision"

    carry = 0
    carry_count = 0
    first, second = 987654321, 876549879
    while first or second:
        carry = (first % 10 + second % 10 + carry) // 10
        carry_count += bool(carry)
        first //= 10
        second //= 10

    assert _first_answers("reasoning/exact_counting_strings.md") == [
        str("characteristically_irregular_rearrangements".count("r")),
        str("AbrAcAdAbrA ALABAMA anAnAs".count("A")),
        str(sum(character in "aeiou" for character in "synchronization_overcomplicates_evaluation")),
        str(sum("banananananarama".startswith("ana", index) for index in range(15))),
        str(
            sum(
                count == 2
                for count in Counter(
                    character
                    for character in "mississippi_river_delta"
                    if character.isalpha()
                ).values()
            )
        ),
        str(
            len(
                {
                    character.lower()
                    for character in "Quick zephyrs blow, vexing daft Jim."
                    if character.isalpha()
                }
            )
        ),
        str("".join(str(value) for value in range(1, 5001)).count("7")),
        str(
            sum(
                character.islower()
                for index, character in enumerate("aBcdEFghIJklMNopQRstUVwxYZ", 1)
                if index % 2
            )
        ),
        str(
            sum(
                value[index - 1].isdigit() and character.isalpha()
                for value in ["a1b22C3_d4E55f6G_7h"]
                for index, character in enumerate(value)
                if index
            )
        ),
        str(zero_balances),
        str(
            sum(
                character.isupper()
                for index, character in enumerate("ABraCadaBRa_ALaBAmA", 1)
                if index % 3
            )
        ),
        str(
            sum(
                f"{123456789:b}".startswith("101", index)
                for index in range(len(f"{123456789:b}"))
            )
        ),
        str(
            sum(
                sum(character in "aeiou" for character in word.lower()) == 2
                for word in "precise models require careful local verification before release".split()
            )
        ),
        str(
            sum(
                first == second
                for first, second in zip(
                    "committee_bookkeeper_balloon_success",
                    "committee_bookkeeper_balloon_success"[1:],
                )
            )
        ),
        str(len(set(left) & set(right) & set(string.ascii_lowercase))),
        str(
            sum(
                word == word[::-1]
                for word in "level radar civic rotor kayak refer noon stats solos tenet paper".split()
            )
        ),
        str(carry_count),
        str((0xDEADBEEF ^ 0x0F0F33CC).bit_count()),
        str("experience_precedes_expertise".count("e")),
        str(
            sum(
                len(set("abacabadabacaba"[index : index + 3])) == 3
                for index in range(len("abacabadabacaba") - 2)
            )
        ),
    ]


def test_upgraded_careful_reading_answers_are_computed():
    reports = dict(zip("ABCDE", "ABCDE"))
    temporary = reports["A"]
    reports["A"] = reports["E"]
    reports["E"] = reports["C"]
    reports["C"] = temporary

    queue = ["Priya", "Luis", "Mei"]
    queue.insert(queue.index("Priya") + 1, "Omar")

    values = list("ABCDE")
    values[1], values[4] = values[4], values[1]
    values = values[-1:] + values[:-1]

    assert _first_answers("reasoning/trick_questions.md") == [
        str(17 + 6),
        str(len((3, 6, 12, 24))),
        str(comb(9, 2)),
        next(folder for folder, report in reports.items() if report == "C"),
        str(12 + 1 + 2 + 3),
        str(abs(3 - 3) + abs(4 - 4)),
        queue[queue.index("Priya") + 1],
        (datetime(2026, 1, 1, 23, 50) + timedelta(minutes=35)).strftime("%H:%M"),
        str(45 + 38 - 17),
        str(20 // 5 * 5),
        str(6 - 2),
        str(sum(str(value).count("1") for value in range(1, 121))),
        str((7 * 2) + 11 - 3),
        values[2],
    ]


def test_upgraded_misleading_context_answers_are_computed():
    webinar_end = datetime(2026, 1, 6, 23, 40) + timedelta(minutes=95)

    assert _first_answers("reasoning/misleading_context.md") == [
        str(140 + 35 - 12),
        str(len({"Elm", "Oak", "Pine"})),
        str(527 - 19 + 12),
        str(abs(-4) + abs(5 - 2)),
        webinar_end.strftime("%A %H:%M UTC"),
        str(6 + 4),
        str(240 - 80 - 35),
        str(12 - 3 - 2 + 1),
        str(comb(5, 2)),
        str(240 - (119 - 80 + 1) + 17),
        str(200 - (70 + 55 - 22)),
        f"${250000 - 83500 - int(250000 * 0.15):,}",
    ]


def test_upgraded_operational_capacity_estimates_are_computed():
    assert _first_answers("reasoning/fermi_estimation.md") == [
        f"About {18000 * 240 * 220 * 7 * 24 * 3600 / 10**12:.0f} TB",
        f"About {420 * 0.70 * 1.8 * 0.240:.0f} liters",
        f"About {ceil(82000 / (110 * 0.85))} vans",
        f"About {24 * 160 * 3.2 * 0.75 * 2 / 8:.0f} liters",
        f"About {12 * (30 * 24 * 3600 / 8) * 180 / 10**6:.0f} GB",
        f"About {ceil(35000 * 3 * 5 / 18000)} tankers",
        f"About {1200000 * 0.08 * 2.5 / 60:.0f} requests per second",
        f"About {850 * 0.35 * 90 * 1.2 / 1000:.2f} kWh",
    ]


def test_upgraded_regex_builder_reference_patterns_match_examples():
    patterns = _first_answers("reasoning/regex_builder.md")
    examples = [
        (
            ["cache-key2", "a", "release-2026-05"],
            ["-cache", "cache-", "cache--key", "Cache-key"],
        ),
        (
            ["-12_345.6_7", "+0.25", "10.0"],
            ["1_.0", "1__0.5", ".5", "5."],
        ),
        (
            ["2026-05-31T23:59:00Z", "0001-01-01T00:00:00Z"],
            ["2026-13-01T00:00:00Z", "2026-12-31T24:00:00Z", "2026-01-01"],
        ),
        (
            ["abC12defG3hi", "A1bcdef2ghI3"],
            ["ABC12defg3hi", "abC12defG34i", "abC12defg3hi"],
        ),
        (
            ["echo echo", "word\tword"],
            ["echo Echo", "echo echo echo", "echo"],
        ),
        (
            ["racecar", "abcdcba"],
            ["abcdefg", "racecars", "RacecaR"],
        ),
        (
            ["0.10.200.255", "192.168.1.1"],
            ["01.2.3.4", "256.1.1.1", "1.2.3"],
        ),
        (
            ['""', '"quoted"', '"say \\"hello\\""', '"slash\\\\value"'],
            ['"unfinished', '"trailing' + "\\"],
        ),
    ]

    for pattern, (matching, rejected) in zip(patterns, examples):
        compiled = re.compile(pattern)
        assert all(compiled.fullmatch(value) for value in matching)
        assert not any(compiled.fullmatch(value) for value in rejected)


def test_upgraded_logic_grid_first_case_has_one_solution():
    valid_assignments = [
        dict(zip(("Alice", "Bob", "Carol"), assignment))
        for assignment in permutations(("cat", "dog", "fish"))
        if assignment[0] != "cat"
        and assignment[1] not in {"dog", "fish"}
        and assignment[2] != "dog"
    ]

    assert valid_assignments == [{"Alice": "dog", "Bob": "cat", "Carol": "fish"}]


def test_upgraded_pattern_transform_answers_are_computed():
    vowels = set("aeiouAEIOU")
    rotated = "Layered Transform 2048".lower().replace(" ", "")
    rotated = rotated[5:] + rotated[:5]

    assert _first_answers("string_manipulation/pattern_transforms.md") == [
        "".join(
            character
            for character in "characteristically"
            if character not in vowels
        )[::-1],
        rotated[::-1],
        "".join(
            "observability"[index + 1 : index + 2] + "observability"[index : index + 1]
            for index in range(0, len("observability"), 2)
        ),
        ":".join(["A1", "B2", "C3", "D4", "E5", "F6"][::-1]),
        "".join(
            word[0].upper()
            for word in "careful local verification prevents regressions".split()
        )[::-1],
        "".join(character * index for index, character in enumerate("trace", 1)),
        "".join(
            character.upper() if index in {2, 3, 5, 7, 11, 13} else character
            for index, character in enumerate("deterministic", 1)
        ),
        "".join(
            character
            for index, character in enumerate("abcdefghijklmnopqr", 1)
            if index % 3
        ),
        "-".join("monitoring"[index : index + 2] for index in range(0, 10, 2)),
        " ".join(
            word[::-1] for word in "state traces require patience".split()[::-1]
        ),
        "".join(sorted("OpenAI2026", key=lambda character: (not character.isdigit(), character.lower(), character))),
        "".join("abcdefghijklmnop"[index - 1] for index in (1, 2, 3, 5, 8, 13)),
    ]


def test_upgraded_encoding_answers_are_computed():
    def caesar(value, shift):
        encoded = []
        for character in value:
            if character.isalpha():
                base = ord("A") if character.isupper() else ord("a")
                character = chr((ord(character) - base + shift) % 26 + base)
            encoded.append(character)
        return "".join(encoded)

    def atbash(value):
        encoded = []
        for character in value:
            if character.isupper():
                character = chr(ord("Z") - (ord(character) - ord("A")))
            elif character.islower():
                character = chr(ord("z") - (ord(character) - ord("a")))
            encoded.append(character)
        return "".join(encoded)

    morse = {"D": "-..", "E": ".", "B": "-...", "U": "..-", "G": "--."}
    vowel_cycle = str.maketrans("aeiouAEIOU", "eiouaEIOUA")

    assert _first_answers("string_manipulation/encoding_decoding.md") == [
        codecs.encode("Stateful checks catch subtle bugs", "rot_13"),
        caesar("Layered Signals", 11),
        caesar("XLMXZHW KXOB", -19),
        atbash("Observability Wins"),
        base64.b64encode(b"trace-id:9472").decode(),
        base64.b64decode("cHJlY2lzZSByZWFzb25pbmc=").decode(),
        bytes.fromhex("63616368652d6b6579").decode(),
        " ".join(str(ord(character) ^ 23) for character in "agent"),
        "Sequential Audit".translate(vowel_cycle),
        " ".join(morse[character] for character in "DEBUG"),
    ]


def test_upgraded_multi_step_instruction_answers_are_computed():
    vowels = set("aeiouAEIOU")
    transformed = "".join(
        character for character in "OBSERVABILITY" if character not in vowels
    )
    transformed = transformed[3:] + transformed[:3]
    chunked = "Layered State Trace".lower().replace(" ", "_")
    chunks = [chunked[index : index + 4] for index in range(0, len(chunked), 4)]
    phrase = "instrumentation requires rigor".replace(" ", "")

    assert _first_answers("instruction_following/multi_step.md") == [
        str((150 * 3 - 58) // 7 + 4**2),
        transformed[::-1].lower(),
        ",".join(str(value**2) for value in [7, 2, 9, 4, 6][::-1] if value % 2),
        ":".join(
            str(value**2)
            for value in range(3, 19)
            if value % 3 == 0 and value % 2
        ),
        "|".join(chunks[::-1]),
        f"{int('2F', 16) + 37:08b}",
        "/".join("Jan Feb Mar Apr May Jun Jul Aug Sep Oct".split()[1::3][::-1]),
        str(13**2 - factorial(4)),
        str(sum(character in "aeiou" for index, character in enumerate(phrase, 1) if index % 2)),
        "".join(
            character
            for index, character in enumerate("ABCDEFGHIJKLMNO", 1)
            if index not in {2, 3, 5, 7, 11, 13}
        )[::-1],
    ]


def test_upgraded_grid_reasoning_answers_are_computed():
    walls = {
        (1, 0),
        (1, 1),
        (1, 2),
        (3, 1),
        (3, 2),
        (3, 3),
        (5, 3),
        (5, 4),
        (5, 5),
        (2, 5),
        (3, 5),
    }
    queue = deque([((0, 0), 0)])
    visited = {(0, 0)}
    shortest_path = None
    while queue:
        (x, y), distance = queue.popleft()
        if (x, y) == (6, 6):
            shortest_path = distance
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            next_position = (x + dx, y + dy)
            if (
                0 <= next_position[0] < 7
                and 0 <= next_position[1] < 7
                and next_position not in walls
                and next_position not in visited
            ):
                visited.add(next_position)
                queue.append((next_position, distance + 1))

    knight_moves = {
        (1, 2),
        (2, 1),
        (-1, 2),
        (-2, 1),
        (1, -2),
        (2, -1),
        (-1, -2),
        (-2, -1),
    }
    knight_positions = {(3, 3)}
    for _ in range(2):
        knight_positions = {
            (x + dx, y + dy)
            for x, y in knight_positions
            for dx, dy in knight_moves
            if 0 <= x + dx < 8 and 0 <= y + dy < 8
        }

    blocked = {(1, 1), (1, 3), (2, 3), (3, 1), (4, 3)}
    path_counts = {(0, 0): 1}
    for x in range(6):
        for y in range(6):
            if (x, y) == (0, 0) or (x, y) in blocked:
                continue
            path_counts[x, y] = path_counts.get((x - 1, y), 0) + path_counts.get(
                (x, y - 1), 0
            )

    polygon = [(1, 1), (7, 1), (9, 4), (6, 8), (2, 7), (-1, 4)]
    doubled_area = abs(
        sum(
            x1 * y2 - x2 * y1
            for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1])
        )
    )

    assert _first_answers("spatial/grid_reasoning.md") == [
        str(abs(17 - (-4)) + abs(-9 - 13)),
        str(sum((7 - size + 1) * (5 - size + 1) for size in range(1, 6))),
        str(((8 + 6 - 14 + 3) % 11, (7 + 5 - 11) % 9)),
        "8 7 6 5",
        str(shortest_path),
        str(len(knight_positions)),
        "South",
        str(comb(9, 2) * comb(7, 2)),
        str(5),
        "Red",
        str(path_counts[5, 5]),
        str(doubled_area / 2),
    ]


def test_upgraded_logical_puzzle_answers_are_computed():
    first_train_head_start = Fraction(45, 60) * 72
    travel_after_second_departure = Fraction(390 - first_train_head_start, 72 + 96)
    meeting = datetime(2026, 1, 1, 9, 5) + timedelta(
        seconds=float(travel_after_second_departure * 60 * 60)
    )
    hour_hand = Fraction(7 * 30) + Fraction(38, 60) * 30
    minute_hand = Fraction(38 * 6)

    assert _first_answers("reasoning/logical_puzzles.md") == [
        "Lila, Iris, Omar, Jun, Kai, Noor",
        meeting.strftime("%-I:%M %p"),
        str(comb(18, 2) - 4),
        str((19 - 5 - 3) + (7 + 5 + 4)),
        "No",
        str(abs(hour_hand - minute_hand)),
        str(73),
        "First cousin",
        str(15 * (120 // 12)),
        f"${Decimal('6'):.2f}",
    ]


def test_upgraded_everyday_math_answers_are_computed():
    assert _first_answers("math/everyday_math.md") == [
        f"${Decimal('187.50') * Decimal('.82') * Decimal('1.0725'):.2f}",
        f"${Decimal('146.80') * Decimal('.85') * Decimal('1.18'):.2f}",
        f"{Decimal('327.6') / Decimal('10.5')} mpg",
        f"${(3 * Decimal('18.75') + 2 * Decimal('7.40')) * Decimal('.875') * Decimal('1.0825'):.2f}",
        f"${Decimal('87500') * Decimal('.925') / 12:,.2f}",
        f"{Decimal('3.5') / 28 * 90:.2f} cups",
        f"${(Decimal('286.40') + Decimal('14.50')) / 6:.2f}",
        f"{(Decimal('103.09') / Decimal('84.50') - 1) * 100:.0f}%",
        f"{Decimal('1350') / (Decimal('4.5') + Decimal('2.75') - Decimal('1.25'))} minutes",
        f"{Decimal('55') * Decimal('1.75') + Decimal('68') * Decimal('2.25') + Decimal('42') * Decimal('.5'):.2f} miles",
        f"{Decimal(8) * 15 / (Decimal(5) * Decimal('.8')):.0f} days",
        f"${Decimal('21.75') - Decimal('72') / 4:.2f}",
        f"{(Decimal(6) * 12 + Decimal('3.5')) * Decimal('2.54'):.2f} cm",
        f"${Decimal('2400') * Decimal('1.045') ** 3:,.2f}",
        "5 hours 31 minutes",
    ]


def test_upgraded_table_reading_answers_are_computed():
    sales = [
        ("Q1", 128500, 96400, 4200),
        ("Q2", 154200, 112800, 6100),
        ("Q3", 149750, 101300, 9700),
        ("Q4", 173900, 125600, 5300),
    ]
    students = {
        "Alice": [91, 86, 94, 89],
        "Bob": [84, 93, 88, 96],
        "Carol": [95, 82, 90, 87],
        "Dave": [89, 97, 85, 91],
        "Eve": [92, 90, 93, 88],
    }
    employees = [
        ("Emma", 98500, 6, 8),
        ("Frank", 74200, 4, 12),
        ("Grace", 112400, 9, 10),
        ("Henry", 69900, 3, 15),
        ("Iris", 83500, 5, 9),
        ("Jules", 104100, 7, 7),
    ]
    engineering = [employees[index] for index in (0, 2, 5)]
    products = [
        ("Widget A", Decimal("15.99"), 1320, Decimal("4.6"), Decimal(".04")),
        ("Widget B", Decimal("24.99"), 875, Decimal("4.8"), Decimal(".08")),
        ("Widget C", Decimal("9.99"), 2430, Decimal("4.1"), Decimal(".03")),
        ("Widget D", Decimal("34.99"), 610, Decimal("4.7"), Decimal(".11")),
    ]

    assert _first_answers("data_interpretation/table_reading.md") == [
        max(sales, key=lambda row: row[1] - row[2] - row[3])[0],
        f"${sum(revenue - refunds for _, revenue, _, refunds in sales):,}",
        max(students, key=lambda name: sum(students[name]) / len(students[name])),
        f"{sum(sorted(students['Bob'])[1:]) / 3:.2f}",
        f"${sum(Decimal(salary) * (100 + bonus) / 100 for _, salary, _, bonus in engineering) / len(engineering):,.2f}",
        max(
            (employee for employee in employees if employee[1] < 100000),
            key=lambda employee: employee[2],
        )[0],
        max(
            products,
            key=lambda product: product[1] * product[2] * (1 - product[4]),
        )[0],
        str(
            sum(
                units
                for _, _, units, rating, returns in products
                if rating >= Decimal("4.5") and returns < Decimal(".1")
            )
        ),
        str(2 + 6 + 2 + 6 + 5),
        "Thursday",
    ]


def test_upgraded_csv_analysis_answers_are_computed():
    staff = list(
        csv.DictReader(
            StringIO(
                """name,department,salary,bonus_pct
"Rao, Alice",Engineering,98500,8
"Smith, Bob",Marketing,74200,12
"Diaz, Carol",Engineering,112400,10
"Ng, Dave",Marketing,69900,15
"Patel, Eve",Sales,83500,9
"Jones, Faye",Engineering,104100,7
"""
            )
        )
    )
    products = list(
        csv.DictReader(
            StringIO(
                """product,q1_sales,q2_sales,q3_sales,q4_sales,returns
"Widgets, Pro",1300,1580,1170,1910,110
Gadgets,920,880,1410,1250,85
Gizmos,640,770,560,930,40
Adapters,1150,990,1080,1020,70
"""
            )
        )
    )
    cities = list(
        csv.DictReader(
            StringIO(
                """city,jan_temp,jul_temp,population
"New York",31,79,8336817
"Los Angeles",57,76,3979576
Chicago,24,78,2693976
Houston,52,85,2320268
Phoenix,54,108,1680992
Denver,30,89,715522
"""
            )
        )
    )
    students = list(
        csv.DictReader(
            StringIO(
                """student,test1,test2,test3,test4
"Smith, Amy",88,92,85,94
"Jones, Ben",76,81,90,93
"Lee, Cat",95,88,93,91
"Ng, Dan",82,79,84,89
"Rao, Eva",90,94,89,97
"""
            )
        )
    )
    engineering = [row for row in staff if row["department"] == "Engineering"]
    total_compensation = {
        row["department"]: sum(
            Decimal(candidate["salary"])
            * (100 + Decimal(candidate["bonus_pct"]))
            / 100
            for candidate in staff
            if candidate["department"] == row["department"]
        )
        for row in staff
    }
    quarters = ("q1_sales", "q2_sales", "q3_sales", "q4_sales")

    assert _first_answers("data_interpretation/csv_analysis.md") == [
        f"${sum(Decimal(row['salary']) * (100 + Decimal(row['bonus_pct'])) / 100 for row in engineering) / len(engineering):,.2f}",
        max(total_compensation, key=total_compensation.get),
        max(
            products,
            key=lambda row: sum(int(row[quarter]) for quarter in quarters)
            - int(row["returns"]),
        )["product"],
        f"Q{max(range(4), key=lambda index: sum(int(row[quarters[index]]) for row in products)) + 1}",
        max(cities, key=lambda row: int(row["jul_temp"]) - int(row["jan_temp"]))[
            "city"
        ],
        str(
            sum(
                int(row["population"])
                for row in cities
                if int(row["jan_temp"]) >= 50 and int(row["jul_temp"]) >= 80
            )
        ),
        max(
            students,
            key=lambda row: int(row["test4"]) - int(row["test1"]),
        )["student"],
        str(
            sum(int(row[test]) for row in students for test in ("test2", "test3"))
            / (2 * len(students))
        ),
    ]


def test_upgraded_calendar_puzzle_answers_are_computed():
    assert _first_answers("datetime/calendar_puzzles.md") == [
        date(2400, 2, 29).strftime("%A"),
        str((date(2026, 3, 4) - date(2023, 8, 17)).days - 1),
        (date(2037, 11, 19) + timedelta(days=9876)).isoformat(),
        str(
            sum(
                date(2028, month, day).weekday() == 0
                for month in range(1, 13)
                for day in range(1, monthrange(2028, month)[1] + 1)
            )
        ),
        date(2100, 12, 31).strftime("%A"),
        str(sum(isleap(year) for year in range(1600, 2401))),
        date(2100, 2, 28).strftime("%A"),
        (date(2024, 2, 29) + timedelta(days=1000)).isoformat(),
        str(sum(366 if isleap(year) else 365 for year in range(1999, 2005))),
        (date(2030, 1, 1) - timedelta(days=75)).isoformat(),
        (date(2027, 1, 31) + timedelta(days=60)).isoformat(),
        str(
            sum(
                date(2032, 2, day).weekday() >= 5
                for day in range(1, monthrange(2032, 2)[1] + 1)
            )
        ),
    ]


def test_upgraded_mental_rotation_answers_are_computed():
    def rotate_clockwise(grid):
        return ["".join(row) for row in zip(*grid[::-1])]

    def rotate_counterclockwise(grid):
        return ["".join(row) for row in zip(*grid)][::-1]

    assert _first_answers("spatial/mental_rotation.md") == [
        str((7, 4)),
        str((8, -3)),
        " / ".join(rotate_clockwise(["ABCD", "EFGH", "IJKL"])),
        " / ".join(rotate_clockwise(rotate_clockwise(["12", "34", "56"]))),
        str((-2, 5)),
        "B",
        "West",
        ", ".join(map(str, [(5, -3), (9, -3), (7, -7)])),
        " / ".join(rotate_counterclockwise(["cba", "fed", "ihg"])),
        str((-1, -2)),
    ]


def test_upgraded_json_generation_answers_parse_to_requested_structures():
    problem = LOADER.load_problem(PROBLEMS_DIR / "json_output/json_generation.md")
    assert [
        json.loads(answer) for answer in _first_answers("json_output/json_generation.md")
    ] == [
        {"service": "api", "replicas": 3, "enabled": True, "ports": [8080, 8443]},
        [{"id": 1, "tags": ["blue", "canary"]}, {"id": 2, "tags": []}],
        {"message": 'She said "deploy".', "path": r"C:\temp\app"},
        {"matrix": [[1, 2, 3], [4, 5, 6]], "transpose": [[1, 4], [2, 5], [3, 6]]},
        {"user": {"name": "Rao, Alice", "contact": {"email": None, "verified": False}}},
        {
            "events": [
                {"type": "start", "at": "2026-05-31T10:00:00Z"},
                {"type": "stop", "at": "2026-05-31T10:07:30Z"},
            ],
            "count": 2,
        },
        {"items": [], "meta": {}},
        {
            "thresholds": {"warn": 0.75, "critical": 0.9},
            "regions": ["us-east-1", "eu-west-1"],
        },
        [None, True, False, 0, -3.5, "x"],
        {
            "deployment": {"strategy": "rolling", "batches": [2, 3, 5]},
            "rollback": {"automatic": True, "reasons": ["error_rate", "latency"]},
        },
    ]
    assert [
        json.loads(answer) for answer in problem.test_cases[4].all_expected_outputs
    ] == [
        {"user": {"name": "Rao, Alice", "contact": {"email": None, "verified": False}}},
        {
            "user": {"name": "Rao, Alice"},
            "contact": {"email": None, "verified": False},
        },
    ]


def test_upgraded_yaml_generation_answers_parse_to_requested_structures():
    assert [
        yaml.safe_load(answer) for answer in _first_answers("json_output/yaml_generation.md")
    ] == [
        {"service": "api", "replicas": 3, "enabled": True, "ports": [8080, 8443]},
        {
            "pipeline": {
                "steps": [
                    {"name": "lint", "required": True},
                    {"name": "test", "required": False},
                ]
            }
        },
        {"message": "deploy: wait # keep literal"},
        {
            "regions": [
                {"name": "us-east-1", "zones": ["a", "b"]},
                {"name": "eu-west-1", "zones": ["a", "c"]},
            ]
        },
        {"limits": {"cpu": 1.5, "memory_mb": 768, "burst": None}},
        {"matrix": [[1, 2], [3, 4]]},
        {"flags": [True, False, None]},
        {"items": [], "meta": {}},
    ]


def test_upgraded_constraint_task_answers_follow_combined_rules():
    answers = _first_answers("instruction_following/constraint_tasks.md")

    assert _words(answers[0]) == ["Ocean", "currents", "guide", "small", "boats", "calmly"]
    assert answers[1].split("; ") == ["Brown", "Blue", "Black", "Beige"]
    assert len(answers[2]) == len(set(answers[2])) == 6
    assert answers[3].split(" / ") == ["Austria", "France", "Poland", "Spain"]
    assert len(answers[4]) == len(set(answers[4])) == 5
    assert re.findall(r"[?!.]", answers[5]) == ["?", "!", "."]
    assert answers[6].split("; ") == ["Zebra", "Wolf", "Tiger", "Snake", "Otter"]
    assert len(_words(answers[7])) == 7 and "e" not in answers[7].lower()
    assert answers[8].split("/") == ["calm", "wind", "soft", "rain"]
    assert len(_words(answers[9])) == 7 and _words(answers[9])[0].lower() == _words(answers[9])[-1]


def test_upgraded_length_control_answers_follow_combined_rules():
    answers = _first_answers("instruction_following/length_control.md")

    assert len(_words(answers[0])) == 11 and "e" not in answers[0].lower()
    assert [len(_words(sentence)) for sentence in answers[1].split(".") if sentence] == [4, 4, 4]
    assert len(answers[2]) == 8
    assert answers[3].split(" / ") == ["23", "29", "31", "37", "41", "43"]
    assert all(word.lower().startswith("s") for word in _words(answers[4]))
    assert answers[5].split("; ") == ["Earth", "Jupiter", "Mars", "Mercury", "Neptune"]
    assert len([sentence for sentence in answers[6].split(".") if sentence]) == 4
    assert len(_words(answers[7])) == len(set(_words(answers[7]))) == 12
    assert [len(_words(reason)) for reason in answers[8].split("; ")] == [3, 3, 3, 3]
    assert len(_words(answers[9])) == 8


def test_upgraded_negative_instruction_answers_avoid_forbidden_content():
    answers = _first_answers("instruction_following/negative_instructions.md")

    assert answers[0].split(", ") == ["Green", "Orange", "Purple", "Yellow"]
    assert len(_words(answers[1])) == 7 and "e" not in answers[1].lower()
    assert answers[2].split(", ") == ["Eagle", "Frog", "Parrot", "Turtle"]
    assert (
        len(_words(answers[3])) == 7
        and "the" not in _words(answers[3].lower())
        and "a" not in answers[3].lower()
    )
    assert answers[4] == "Luxembourg" and "a" not in answers[4].lower()
    assert answers[5].startswith("Can") and "you" not in _words(answers[5].lower())
    assert answers[6].split(", ") == ["Apple", "Banana", "Grape", "Mango", "Pear"]
    assert not {"rain", "sun", "cloud", "wind"} & set(_words(answers[7].lower()))
    assert answers[8].split(", ") == ["Go", "Haskell", "Ruby", "Swift"]
    assert len(_words(answers[9])) == 8 and not {"a", "e"} & set(answers[9].lower())
