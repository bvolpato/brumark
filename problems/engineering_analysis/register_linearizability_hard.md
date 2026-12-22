---
name: Staff Hard Register Linearizability
description: Check overlapping register histories against real-time ordering
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

A single register starts at `0`. Each operation linearizes at one instant between
its call and return. If one operation returns strictly before another is called,
the first must linearize first. A write stores its value; a read returns the
latest value in the chosen linearization.

Output exactly `linearizable` if any valid total order exists, otherwise
`not linearizable`.

# Test Cases

## case_1
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op6 | 0 | 9 | write(3) | ok |
| op8 | 0 | 8 | write(4) | ok |
| op4 | 1 | 7 | read() | 0 |
| op3 | 8 | 15 | write(2) | ok |
| op5 | 12 | 22 | read() | 4 |
| op7 | 12 | 15 | read() | 4 |
| op2 | 14 | 21 | read() | 4 |
| op1 | 17 | 23 | write(1) | ok |
-->
linearizable
## case_2
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op2 | 4 | 7 | read() | 0 |
| op7 | 4 | 14 | read() | 0 |
| op5 | 5 | 8 | read() | 1 |
| op8 | 8 | 11 | write(4) | ok |
| op6 | 10 | 19 | write(3) | ok |
| op1 | 12 | 21 | write(1) | ok |
| op4 | 12 | 18 | read() | 4 |
| op3 | 13 | 18 | write(2) | ok |
-->
not linearizable
## case_3
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op1 | 4 | 11 | write(1) | ok |
| op2 | 5 | 12 | read() | 2 |
| op5 | 6 | 12 | read() | 0 |
| op4 | 8 | 13 | read() | 2 |
| op3 | 10 | 15 | write(2) | ok |
| op8 | 10 | 19 | write(4) | ok |
| op7 | 12 | 17 | read() | 2 |
| op6 | 13 | 16 | write(3) | ok |
-->
linearizable
## case_4
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op5 | 0 | 5 | read() | 3 |
| op8 | 0 | 6 | write(4) | ok |
| op6 | 1 | 8 | write(3) | ok |
| op4 | 2 | 9 | read() | 0 |
| op3 | 3 | 10 | write(2) | ok |
| op2 | 7 | 10 | read() | 0 |
| op1 | 11 | 20 | write(1) | ok |
| op7 | 14 | 19 | read() | 4 |
-->
not linearizable
## case_5
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op4 | 0 | 10 | read() | 1 |
| op1 | 7 | 14 | write(1) | ok |
| op7 | 10 | 18 | read() | 1 |
| op6 | 11 | 16 | write(3) | ok |
| op5 | 13 | 22 | read() | 1 |
| op3 | 15 | 25 | write(2) | ok |
| op2 | 18 | 24 | read() | 4 |
| op8 | 18 | 23 | write(4) | ok |
-->
linearizable
## case_6
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op3 | 2 | 10 | write(2) | ok |
| op4 | 5 | 9 | read() | 1 |
| op6 | 5 | 9 | write(3) | ok |
| op8 | 7 | 11 | write(4) | ok |
| op1 | 10 | 14 | write(1) | ok |
| op7 | 11 | 21 | read() | 2 |
| op2 | 12 | 22 | read() | 1 |
| op5 | 12 | 16 | read() | 2 |
-->
not linearizable
## case_7
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op3 | 1 | 7 | write(2) | ok |
| op5 | 5 | 12 | read() | 0 |
| op2 | 11 | 16 | read() | 1 |
| op4 | 14 | 18 | read() | 3 |
| op8 | 14 | 18 | write(4) | ok |
| op1 | 16 | 25 | write(1) | ok |
| op7 | 16 | 25 | read() | 1 |
| op6 | 17 | 22 | write(3) | ok |
-->
linearizable
## case_8
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op6 | 2 | 8 | write(3) | ok |
| op8 | 7 | 16 | write(4) | ok |
| op4 | 9 | 15 | read() | 4 |
| op5 | 9 | 18 | read() | 1 |
| op2 | 11 | 18 | read() | 3 |
| op1 | 12 | 20 | write(1) | ok |
| op3 | 18 | 24 | write(2) | ok |
| op7 | 18 | 24 | read() | 0 |
-->
not linearizable
## case_9
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op8 | 0 | 6 | write(4) | ok |
| op3 | 1 | 8 | write(2) | ok |
| op2 | 4 | 13 | read() | 0 |
| op7 | 6 | 10 | read() | 2 |
| op6 | 10 | 18 | write(3) | ok |
| op5 | 11 | 21 | read() | 4 |
| op4 | 15 | 24 | read() | 1 |
| op1 | 18 | 22 | write(1) | ok |
-->
linearizable
## case_10
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op6 | 0 | 9 | write(3) | ok |
| op4 | 3 | 9 | read() | 1 |
| op5 | 3 | 7 | read() | 0 |
| op7 | 11 | 16 | read() | 3 |
| op3 | 12 | 18 | write(2) | ok |
| op1 | 13 | 23 | write(1) | ok |
| op8 | 13 | 19 | write(4) | ok |
| op2 | 16 | 25 | read() | 4 |
-->
not linearizable
## case_11
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op7 | 0 | 6 | read() | 0 |
| op3 | 3 | 13 | write(2) | ok |
| op1 | 7 | 14 | write(1) | ok |
| op2 | 7 | 12 | read() | 2 |
| op8 | 9 | 15 | write(4) | ok |
| op5 | 10 | 16 | read() | 2 |
| op6 | 14 | 19 | write(3) | ok |
| op4 | 16 | 25 | read() | 3 |
-->
linearizable
## case_12
| Op | Call | Return | Operation | Result |
|---|---:|---:|---|---|
| op3 | 1 | 10 | write(2) | ok |
| op7 | 2 | 7 | read() | 0 |
| op8 | 8 | 17 | write(4) | ok |
| op2 | 13 | 22 | read() | 3 |
| op4 | 13 | 18 | read() | 3 |
| op5 | 13 | 23 | read() | 0 |
| op6 | 16 | 25 | write(3) | ok |
| op1 | 17 | 20 | write(1) | ok |
-->
not linearizable
