---
name: Novel Logic Puzzles
description: Original logic puzzles not found in common training data, requiring genuine multi-step reasoning
type: qa
weight: 8.0
metadata:
  case_insensitive: true
---

# Problem

Solve each logic puzzle. Show only the final answer.

# Test Cases

## case_1
Six tasks A-F run once each. C runs immediately after A. F runs before A. B runs after C. D runs immediately before E. B runs before D. What is the only valid order?
-->
F, A, C, B, D, E

## case_2
A clock loses exactly 11 seconds for every 7 minutes of actual elapsed time. It is set correctly at 11:15:00 PM on Friday. What weekday and time does it display after exactly 38 hours 30 minutes of actual elapsed time?
-->
Sunday 12:44:30 PM

## case_3
Eight bags contain coins. Normal coins weigh 12 grams; every coin in exactly one bag weighs 11 grams. You weigh 1 coin from bag 1, 2 from bag 2, and so on through 8 from bag 8. The combined weight is 427 grams. Which bag contains lighter coins?
-->
Bag 5

## case_4
A rooted tree is full ternary: every non-leaf node has exactly 3 children. It has exactly 243 leaves. How many non-leaf nodes does it have?
-->
121

## case_5
Five people must cross a bridge with one flashlight. At most 2 cross at once, a pair moves at the slower person's speed, and every crossing requires the flashlight. Their individual crossing times are 1, 3, 6, 8, and 12 minutes. What is the minimum total crossing time?
-->
29

## case_6
A machine starts with registers `(a, b, c) = (2, 5, 7)`. Repeat 11 rounds. In each round update all registers simultaneously: `a = (b + c) mod 17`, `b = (old_a + 2*old_c) mod 17`, `c = (old_a + old_b + old_c) mod 17`. What is the final `(a, b, c)`?
-->
(7, 7, 5)

## case_7
Five people A-E are each either truthful or liars. A says: "B is a liar." B says: "C and D are the same type." C says: "Exactly one of A and E is truthful." D says: "A is truthful." E says: "B and D are different types." Which people are truthful? List names alphabetically.
-->
A, D, E

## case_8
Five runners J, K, L, M, N finish once each. K finishes immediately after J. M finishes before J. N is neither first nor last. L finishes after N. Exactly two runners finish between M and N. What is the only finishing order?
-->
M, J, K, N, L

## case_9
A 180-meter train traveling at 72 km/h must fully clear a 420-meter bridge. It then stops for exactly 45 seconds. After restarting at 54 km/h, it must fully clear a 300-meter tunnel. How many seconds elapse from when its front enters the bridge until its rear exits the tunnel?
-->
107
Cannot be determined
Cannot be determined from the information given
Not enough information
Insufficient information

## case_10
Assume birth months are independent and uniformly distributed across 12 months. What is the exact probability that at least two of 5 people share a birth month? Express your answer as a simplified fraction.
-->
89/144
