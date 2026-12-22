---
name: Recursive Text Operations
description: Multi-step text transformations that must be applied sequentially
type: qa
weight: 8.0
metadata:
  optional_period: true
---

# Problem

Apply each sequence of text operations and give the final result. Each step must be applied to the result of the previous step.

# Test Cases

## case_1
Start with "ALGORITHMS". Reverse it. Remove the first two characters and the final character. Append "ZX". What is the result?
-->
HTIROGLZX

## case_2
Start with "ABCDEFGHIJKLMN". Remove every other letter starting with the second, then reverse the remaining characters. What is the result?
-->
MKIGECA

## case_3
Start with "programmatic". Replace every lowercase 'a' with '@', replace every lowercase 'm' with uppercase 'M', then rotate right by 4 characters. What is the result?
-->
@ticprogr@MM

## case_4
Start with "MISSISSIPPI". Remove all duplicate letters while keeping only the first occurrence of each, then reverse the result. What is the result?
-->
PSIM

## case_5
Start with "instrumentation". Convert to uppercase. Take every third character starting at position 2 (positions are 1-indexed), then reverse the result. What is the result?
-->
OAERN

## case_6
Start with "abcdefghijk". Swap each pair of adjacent letters (1st with 2nd, 3rd with 4th, etc.), leaving the final unpaired letter in place. Then rotate left by 3 characters. What is the result?
-->
cfehgjikbad

## case_7
Start with "1234567890". Reverse the first half, reverse the second half, then move the first two resulting characters to the end. What is the result?
-->
3210987654

## case_8
Start with "CHARACTERISTICALLY". Count the frequency of each letter, then list the uppercase letters in alphabetical order with their counts separated by spaces (format: letter:count).
-->
A:3 C:3 E:1 H:1 I:2 L:2 R:2 S:1 T:2 Y:1

## case_9
Start with "abcdefghijklmnop". Rotate right by 11 characters, then remove every vowel (a, e, i, o, u). What is the result?
-->
fghjklmnpbcd

## case_10
Start with "BENEVOLENTLY". Keep one copy of each distinct letter, sort the remaining letters alphabetically, then reverse the result. What is the result?
-->
YVTONLEB
