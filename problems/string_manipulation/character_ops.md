---
name: Character Operations
description: Character-level string manipulation that challenges tokenizer-based models
type: qa
weight: 1
metadata:
  optional_period: true
---

# Problem

Perform the requested string manipulation. Output ONLY the result.

# Test Cases

## case_1
Reverse the word "algorithm".
-->
mhtirogla

## case_2
Remove all vowels (a, e, i, o, u) from the word "encyclopedia".
-->
ncyclpd

## case_3
How many unique characters are in the word "mississippi"?
-->
4
four

## case_4
Interleave the strings "abc" and "123" character by character.
-->
a1b2c3

## case_5
What letter comes 3 positions after "M" in the English alphabet?
-->
P

## case_6
Write the word "PYTHON" with each letter separated by a hyphen.
-->
P-Y-T-H-O-N

## case_7
Count the number of consonants in the word "extraordinary", treating "y" as a consonant.
-->
8
eight

## case_8
What is the 5th character (1-indexed) of the word "javascript"?
-->
s

## case_9
Take every other letter from "programming" starting with the first letter.
-->
pormig

## case_10
Reverse the word "racecar". Is it the same as the original?
-->
Yes
yes
racecar is a palindrome
It is the same

## case_11
Replace every "a" in "abracadabra" with "x".
-->
xbrxcxdxbrx

## case_12
How many times does the letter "e" appear in the word "nevertheless"?
-->
4
four

## case_13
What are the first 3 and last 3 characters of the word "international"?
-->
int, nal
int and nal
int nal
intnal

## case_14
Write the letters of "HELLO" in reverse order, all lowercase.
-->
olleh

## case_15
Remove duplicate letters from "bookkeeper" keeping only the first occurrence.
-->
bokepr
