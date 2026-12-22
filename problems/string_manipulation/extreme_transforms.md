---
name: Extreme String Manipulation
description: Complex transformations requiring careful attention and multi-pass processing
type: qa
weight: 1.0
metadata:
  optional_period: true
---

# Problem

Perform the requested string manipulation. Give only the resulting string.

# Test Cases

## case_1
Reverse only the words (not the characters within words) in the sentence: "The quick brown fox jumps over the lazy dog"
-->
dog lazy the over jumps fox brown quick The

## case_2
Remove all duplicate characters from the string "abracadabra" keeping only the LAST occurrence of each character.
-->
cdbra

## case_3
Convert "hello_world_foo_bar" from snake_case to camelCase.
-->
helloWorldFooBar

## case_4
Take the string "Programming" and output every other character starting from the first (indices 0, 2, 4, ...).
-->
Pormig

## case_5
Encode the string "AABBBCCCC" using run-length encoding (format: char+count, skip count if 1).
-->
A2B3C4
