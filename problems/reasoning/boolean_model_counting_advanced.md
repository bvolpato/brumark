---
name: Advanced Boolean Model Counting
description: Count satisfying Boolean assignments under interacting constraints
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

For each case, variables are Boolean. Count all satisfying assignments. Output only the count.

# Test Cases

## case_1
Variables are A, B, C, D. Constraints: (A OR B), NOT (A AND C), (B implies D), and (C XOR D). How many assignments satisfy all constraints?
-->
3

## case_2
Variables are A, B, C, D. Exactly two variables are true. In addition, A implies B and C implies NOT D. How many assignments satisfy all constraints?
-->
3

## case_3
Variables are P, Q, R, S, T. Constraints: P XOR Q; R is equivalent to (P AND NOT Q); S XOR T; and P implies S. How many assignments satisfy all constraints?
-->
3

## case_4
Variables are A, B, C, D, E. At least three variables are true. In addition: A XOR B; C implies D; E implies A. How many assignments satisfy all constraints?
-->
4

## case_5
Variables are X1 through X6 arranged in order. Exactly three are true, and no two adjacent variables may both be true. How many assignments satisfy these constraints?
-->
4
