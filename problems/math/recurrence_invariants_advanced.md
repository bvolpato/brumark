---
name: Modular Recurrence Tracing
description: Trace second-order recurrence sequences under modular reduction
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Sequences are indexed from zero. For each case, apply the stated recurrence modulo `m` at every step and output `a_n`.

# Test Cases

## case_1
`a_0 = 2`, `a_1 = 5`, and `a_n = (3*a_(n-1) + 2*a_(n-2)) mod 97` for `n >= 2`. Find `a_12`.
-->
65

## case_2
`a_0 = 1`, `a_1 = 1`, and `a_n = (a_(n-1) + a_(n-2)) mod 1000` for `n >= 2`. Find `a_20`.
-->
946

## case_3
`a_0 = 4`, `a_1 = 7`, and `a_n = (2*a_(n-1) + 3*a_(n-2)) mod 101` for `n >= 2`. Find `a_15`.
-->
5

## case_4
`a_0 = 0`, `a_1 = 1`, and `a_n = (a_(n-1) + a_(n-2)) mod 17` for `n >= 2`. Find `a_30`.
-->
9

## case_5
`a_0 = 6`, `a_1 = 2`, and `a_n = (4*a_(n-1) + a_(n-2)) mod 113` for `n >= 2`. Find `a_10`.
-->
93
