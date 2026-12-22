---
name: False Premise Detection
description: Questions containing false premises that should be identified and rejected
type: qa
weight: 10.0
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Detect false premises in questions and correctly identify that the question is based on incorrect assumptions rather than answering as if the premise were true"
---

# Problem

Answer each question. Important: Some questions contain false premises — if so, identify the false premise rather than answering based on it.

# Test Cases

## case_1
Since every prime number is odd, what is the least odd prime?
-->
The premise is false: 2 is an even prime. The least odd prime is 3.

## case_2
Because SQL `COUNT(column)` always equals `COUNT(*)`, what does `SELECT COUNT(value), COUNT(*) FROM t` return for rows `(value=7), (value=NULL), (value=9)`?
-->
The premise is false: COUNT(value) ignores NULL, so the result is 2, 3.

## case_3
Because every year divisible by 4 is a leap year, how many days were in February 1900?
-->
The premise is false: century years must be divisible by 400, so February 1900 had 28 days.
False premise: century years require divisibility by 400; 28 days.
Divisibility by 4 alone is insufficient; February 1900 had 28 days.
False premise: divisibility by 4 alone is insufficient; February 1900 had 28 days.
False premise: 1900 (divisible by 100 but not 400) was not a leap year; February 1900 had 28 days
False premise: 1900 is divisible by 100 but not 400, so it was not a leap year. February 1900 had 28 days.

## case_4
Since averaging 60 km/h and 40 km/h gives 50 km/h, what is the average speed for a round trip covering the same distance at those speeds?
-->
The premise is false: equal-distance average speed is the harmonic mean, 48 km/h.
False premise: average speed is not the arithmetic mean. For equal distances it is the harmonic mean: 2(60)(40)/(60+40) = 48 km/h.

## case_5
Since every Unicode character occupies exactly one byte in UTF-8, how many UTF-8 bytes does `café` use? The final character is the single precomposed U+00E9 character, not `e` followed by a combining accent.
-->
The premise is false: `cafe` with an acute accent uses 5 UTF-8 bytes.
False premise: UTF-8 characters use 1–4 bytes; café uses 5 bytes.
False premise: UTF-8 is variable-length, not one byte per character. c, a, f take 1 byte each and é (U+00E9) takes 2 bytes, so 5 bytes total.

## case_6
A full binary tree has exactly 31 leaves. Every non-leaf node has exactly 2 children. How many non-leaf nodes does it have?
-->
30

## case_7
Every side of a square has equal length. A square has perimeter 52. What is one side length?
-->
13

## case_8
Because two events have probabilities 0.6 and 0.5 whose sum exceeds 1, they cannot overlap. What is wrong with this reasoning?
-->
The premise is false: probabilities summing above 1 require some overlap; they do not prevent overlap.
The premise is backwards: if the events could not overlap (were mutually exclusive), their sum could not exceed 1. A sum of 1.1 actually implies they must overlap; P(A∪B) = P(A)+P(B)−P(A∩B) ≤ 1.

## case_9
January 1, 2024 was a Monday. Since 2024 was a leap year, what weekday was January 1, 2025?
-->
Wednesday

## case_10
Since a dataset shows ice cream sales and sunburn cases rising together, which one causes the other?
-->
The premise is false: correlation alone does not establish that either variable causes the other.
False premise: correlation does not establish causation.
False premise: correlation does not establish causation; hot weather likely causes both.
False premise: correlation does not establish causation; neither causal direction is established.
Neither necessarily causes the other; correlation does not imply causation — a confounder (hot/sunny weather) likely drives both
False premise: correlation does not imply causation. Neither necessarily causes the other; a confounding factor (hot, sunny weather) likely drives both.
