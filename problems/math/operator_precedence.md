---
name: Ambiguous Operator Precedence
description: Mathematical expressions that exploit order-of-operations confusion and edge cases
type: qa
weight: 8.0
metadata:
  optional_period: true
---

# Problem

Evaluate each expression using standard mathematical order of operations (PEMDAS/BODMAS). Give only the final numeric answer.

# Test Cases

## case_1
Using left-to-right multiplication and division with implicit multiplication treated at the same precedence, evaluate: 18 / 3(2+1) * 2 = ?
-->
36

## case_2
(7 - 3)^3 / 2^2 + 5 * (6 - 4) = ?
-->
26

## case_3
2^(3^2) - 3^3 = ?
-->
485

## case_4
250 - 7 * 13 + 5^3 - 144 / 12 = ?
-->
272

## case_5
((18 / 3) + (2^4 - 7)) * 5 = ?
-->
75

## case_6
floor(17.9 / 3) + ceil(8.01) * 2 = ?
-->
23

## case_7
|-17 + 5| * |3 - 11| - 2^5 = ?
-->
64

## case_8
240 / 6 / 5 * 7 / 2 = ?
-->
28

## case_9
3^(2^3) mod 1000 = ?
-->
561

## case_10
ceil(sqrt(200)) + floor(sqrt(999)) = ?
-->
46

## case_11
(17 mod 5)^4 + (29 mod 6)^3 = ?
-->
141

## case_12
6! / (3! * 2!) + 2^5 = ?
-->
92
