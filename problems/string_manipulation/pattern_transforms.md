---
name: Pattern Transforms
description: Multi-step string transformations requiring careful sequential processing
type: qa
weight: 3
metadata:
  optional_period: true
---

# Problem

Perform the requested string transformation. Output ONLY the result.

# Test Cases

## case_1
Take "characteristically", remove all vowels, then reverse the result.
-->
yllctsrtcrhc

## case_2
Take "Layered Transform 2048", convert to lowercase, remove spaces, rotate the result left by 5 characters, then reverse it.
-->
reyal8402mrofsnartde

## case_3
Take "observability" and swap each pair of adjacent characters. If there is a leftover character, keep it in place.
-->
boesvrbalitiy

## case_4
Split "A1B2C3D4E5F6" into adjacent pairs, reverse the pair order, and join the pairs with colons.
-->
F6:E5:D4:C3:B2:A1

## case_5
Take the first letter of each word in "careful local verification prevents regressions", uppercase them, join them, then reverse the joined result.
-->
RPVLC

## case_6
For "trace", repeat its first character once, second character twice, third character three times, and so on. Join the repetitions.
-->
trraaacccceeeee

## case_7
Take "deterministic" and uppercase characters at 1-based prime-numbered positions. Leave every other character lowercase.
-->
dETeRmInisTiC

## case_8
Take "abcdefghijklmnopqr" and remove characters at 1-based positions divisible by 3.
-->
abdeghjkmnpq

## case_9
Split "monitoring" into adjacent 2-character chunks from the left. Keep a shorter final chunk if needed. Join chunks with dashes.
-->
mo-ni-to-ri-ng

## case_10
Take "state traces require patience", reverse word order, then reverse characters inside each word.
-->
ecneitap eriuqer secart etats

## case_11
Take "OpenAI2026". Sort digits before letters. Sort digits numerically and letters alphabetically without regard to case, preserving original case.
-->
0226AeInOp

## case_12
Take "abcdefghijklmnop" and return characters at 1-based Fibonacci positions 1, 2, 3, 5, 8, and 13.
-->
abcehm
