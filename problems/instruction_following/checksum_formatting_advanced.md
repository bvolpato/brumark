---
name: Checksum Formatting Pipeline
description: Apply exact normalization reversal and modular checksum instructions
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

For each input, follow this pipeline exactly:

1. Remove every character that is not an ASCII letter or digit.
2. Convert letters to uppercase.
3. Reverse the resulting character sequence.
4. Map digits to their integer values and letters `A` through `Z` to values `10` through `35`.
5. Sum mapped values modulo `97`.
6. Output the reversed sequence, a hyphen, and the checksum as exactly two decimal digits (include leading zero if needed).

# Test Cases

## case_1
Input: `Ax-19 q`
-->
Q91XA-79

## case_2
Input: `Model 7B!`
-->
B7LEDOM-15

## case_3
Input: `r2 d2 c3po`
-->
OP3C2D2R-11

## case_4
Input: `Cache-Key_42`
-->
24YEKEHCAC-42

## case_5
Input: `zero/ONE/9`
-->
9ENOOREZ-73
