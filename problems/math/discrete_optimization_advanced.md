---
name: Advanced Discrete Optimization
description: Compute exact optimal values for zero-one knapsack instances
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Each item is listed as `(weight, value)`. Select each item at most once without exceeding capacity. Output the maximum total value.

# Test Cases

## case_1
Capacity `10`; items `(6,30)`, `(3,14)`, `(4,16)`, `(2,9)`.
-->
46

## case_2
Capacity `15`; items `(5,10)`, `(4,40)`, `(6,30)`, `(3,50)`.
-->
120

## case_3
Capacity `12`; items `(2,7)`, `(3,9)`, `(5,14)`, `(6,18)`, `(7,20)`.
-->
36

## case_4
Capacity `20`; items `(9,35)`, `(7,26)`, `(6,22)`, `(5,19)`, `(4,14)`.
-->
76

## case_5
Capacity `11`; items `(1,2)`, `(4,10)`, `(5,12)`, `(6,15)`, `(7,17)`.
-->
27
