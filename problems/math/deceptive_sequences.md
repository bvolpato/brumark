---
name: Deceptive Sequence Prediction
description: Sequences that look like common patterns but aren't
type: qa
weight: 0.5
metadata:
  optional_period: true
---

# Problem

Find the next number in each sequence.

# Test Cases

## fibonacci
1, 1, 2, 3, 5, 8, 13, 21, ?
-->
34

## primes
2, 3, 5, 7, 11, 13, 17, 19, ?
-->
23

## look_and_say
1, 11, 21, 1211, 111221, ?
-->
312211

## circle_regions
Moser's circle-region sequence: 1, 2, 4, 8, 16, 31, ?
-->
57

## fibonacci_from_zero
0, 1, 1, 2, 3, 5, 8, 13, 21, 34, ?
-->
55

## word_letter_counts
3, 3, 5, 4, 4, 3, 5, 5, 4, ?
-->
3

## perfect_squares
1, 4, 9, 16, 25, 36, ?
-->
49
