---
name: Advanced Chinese Remainder Systems
description: Solve simultaneous modular constraints with coprime and compatible moduli
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Find the smallest non-negative integer `x` satisfying every congruence. Output only `x`.

# Test Cases

## case_1
`x ≡ 2 (mod 5)`, `x ≡ 3 (mod 7)`, and `x ≡ 4 (mod 9)`.
-->
157

## case_2
`x ≡ 1 (mod 4)`, `x ≡ 4 (mod 9)`, and `x ≡ 6 (mod 11)`.
-->
193

## case_3
`x ≡ 5 (mod 8)`, `x ≡ 7 (mod 9)`, and `x ≡ 9 (mod 11)`.
-->
493

## case_4
`x ≡ 3 (mod 7)`, `x ≡ 8 (mod 13)`, and `x ≡ 4 (mod 10)`.
-->
164

## case_5
`x ≡ 0 (mod 6)`, `x ≡ 5 (mod 7)`, and `x ≡ 8 (mod 11)`.
-->
96

## case_6
`x ≡ 11 (mod 12)`, `x ≡ 7 (mod 13)`, and `x ≡ 2 (mod 5)`.
-->
527
