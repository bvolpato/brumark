---
name: Exact Character Counting
description: Count occurrences of specific characters in strings - a known LLM weakness
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Count exactly as specified. Give only the number.

# Test Cases

## case_1
How many times does the letter 'r' appear in the phrase "counterrevolutionary rearrangements require rigorous rereading"?
-->
12

## case_2
How many letters are in the word "pneumonoultramicroscopicsilicovolcanoconiosis"?
-->
45

## case_3
Count the number of vowels (a, e, i, o, u) in the sentence: "A queueing theorist quietly audited audiovisual sequences overnight"
-->
30

## case_4
How many times does the letter 'e' appear in the sentence: "Whenever severe weather emerges, experienced engineers recheck every sensor"?
-->
23

## case_5
How many consonants are in the phrase "syzygy rhythm cryptography" if y is treated as a vowel? Ignore spaces.
-->
16

## case_6
How many occurrences of the substring "ana" appear in "banananananana"? Count overlapping occurrences.
-->
6

## case_7
How many whitespace-separated tokens are in this sentence: "Precision matters: count every whitespace-separated token, including hyphenated-words and contractions."
-->
10

## case_8
Count the total number of digit characters in: "Batch A-1042 processed 98 items; batch B-70031 rejected 006 and retried 4 times."
-->
15
