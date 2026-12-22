---
name: Nested Conditional Logic
description: Multi-layered if/then/else chains requiring perfect tracking
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Evaluate each conditional chain precisely. Give only the final answer.

# Test Cases

## case_1
Start with a=17, b=9, c=4. Execute in order:
1. If a > b, set a = a - c; otherwise set b = b + c.
2. If (a + b) mod 5 = 2, set c = 2c + a; otherwise set c = c + b.
3. If c > a, set b = c - b; otherwise set b = a + c.
4. If a + b + c is divisible by 3, set x = ab - c; otherwise set x = cb - a.
What is x?
-->
239

## case_2
Start with score=0 and level=1. Process events in order: +120, +45, -30, +160, +80, -25, +210. After each event, while score is at least 75 * level, subtract 75 * level from score and increment level. What is the final `(score, level)`?
-->
(110, 4)

## case_3
Start with w=12, x=7, y=19, z=4. Execute in order:
1. If w > x, swap w and x.
2. If y > z, swap y and z.
3. If x < y, swap x and y.
4. If w + z > x, swap w and z.
What are the final values of `(w, x, y, z)`?
-->
(19, 12, 4, 7)

## case_4
Given the function f(n): if n is even, return n/2; if n is odd, return 3n+1. Starting with n=97, apply f repeatedly. How many steps until the value first becomes less than 10?
-->
113

## case_5
A traffic light cycles: Green(42s), Flashing Yellow(6s), Red(31s), Green Arrow(11s), then repeats. At t=0, the light turns Green. What state is the light in at t=2026 seconds?
-->
Flashing Yellow

## case_6
x = 11. Loop 18 times. In each iteration apply exactly one rule: if x is divisible by 3, set x = x/3 + 7; otherwise if x is even, set x = x/2 + 5; otherwise set x = 2x - 1. What is x after 18 iterations?
-->
14
