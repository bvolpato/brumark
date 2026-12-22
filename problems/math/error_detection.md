---
name: Error Detection in Computations
description: Find errors in multi-step calculations
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Each problem shows a multi-step calculation. Find the FIRST step where an error occurs and give the correct value for that step. Equivalent reduced fractions are acceptable; repeating the unsimplified calculation is not required.

# Test Cases

## arithmetic_error
Step 1: 1847 - 395 = 1452
Step 2: 1452 * 7 = 10164
Step 3: 10164 + 68 = 10222
Step 4: 10222 / 4 = 2555.5
Which step has the error and what should the correct value be?
-->
Step 3, 10232

## algebra_error
Solving 5(2x - 3) - 4(x + 1) = 23:
Step 1: 10x - 15 - 4x - 4 = 23
Step 2: 6x - 19 = 23
Step 3: 6x = 42
Step 4: x = 7
Step 5: Check: 5(2(7) - 3) - 4(7 + 1) = 55 - 32 = 23
Does any step contain an error?
-->
No error
No

## fraction_error
Step 1: 5/6 - 7/15 + 3/10 = 25/30 - 14/30 + 9/30
Step 2: (25 - 14 + 9) / 30 = 18/30
Step 3: 18/30 = 3/5
Which step first has an error and what should the correct value be?
-->
Step 2, 20/30 = 2/3
Step 2, 20/30
Step 2, 2/3

## percentage_error
A store starts with a $240 item, applies a 15% markup, then applies a 15% discount to the marked-up price, then adds $12 shipping.
Step 1: Markup = 240 * 0.15 = $36
Step 2: Marked-up price = 240 + 36 = $276
Step 3: Discount = 276 * 0.15 = $41.40
Step 4: Price after discount = 276 - 41.40 = $244.60
Step 5: Final charged price = 244.60 + 12 = $256.60
Which step first has an error and what should the correct value be?
-->
Step 4, $234.60
276 - 41.40 = 234.60

## chain_computation
f(x) = 2x + 5, g(x) = 3x^2 - 1
Step 1: f(-4) = 2(-4) + 5 = -3
Step 2: g(f(-4)) = g(-3)
Step 3: g(-3) = 3(-3)^2 - 1 = 3(-9) - 1 = -28
Which step first has an error and what should the correct value be?
-->
Step 3, 26
