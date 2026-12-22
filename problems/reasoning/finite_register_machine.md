---
name: Finite Register Machine Tracing
description: Trace modular state updates through noncommuting instructions
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

A machine stores a pair `(a, b)`, with all arithmetic modulo 10. Execute instruction strings from left to right:

- `A`: set `a = a + b`; leave `b` unchanged.
- `B`: set `b = a + 2*b`; leave `a` unchanged.
- `S`: swap `a` and `b`.
- `R`: simultaneously set `(a, b) = (b, a - b)`.

Output final state as `(a, b)`.

# Test Cases

## case_1
Start at `(2, 7)` and execute `ABSA`.
-->
(2, 9)

## case_2
Start at `(9, 4)` and execute `RABS`.
-->
(9, 9)

## case_3
Start at `(3, 8)` and execute `BBRSA`.
-->
(3, 1)

## case_4
Start at `(0, 6)` and execute `ASRBB`.
-->
(6, 8)

## case_5
Start at `(7, 1)` and execute `RSABAR`.
-->
(9, 7)
