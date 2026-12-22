---
name: Self-Referential Counting
description: Count characters and patterns in the question itself — a fundamental LLM weakness
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Count exactly as specified. Give only the number.

# Test Cases

## case_1
How many times does the letter 'r' appear in the phrase "characteristically irregular rearrangements require rigorous cross-referencing"?
-->
15

## case_2
How many letters are in the word "electroencephalographically"?
-->
27

## case_3
How many times does the letter 'l' appear in "lllllllllllllllllllllllllllllllllllll" (the string enclosed in quotes)?
-->
37

## case_4
How many times does the letter 's' appear in the phrase "statisticians reassess successive sampling assumptions cautiously"?
-->
15

## case_5
How many vowels (a, e, i, o, u) are in the phrase "onomatopoeia euphoniously oscillates around unusual ideas"?
-->
28

## case_6
How many times does the letter 'n' appear in "nonintervention notwithstanding, announcements continued uninterrupted"?
-->
16

## case_7
How many times does the letter 'p' appear in "pepperoni pineapple pizza prompted perplexed participants"?
-->
13

## case_8
How many characters (including spaces and punctuation) are in the phrase "count spaces, commas, and periods."?
-->
34

## case_9
How many whitespace-separated tokens are in this sentence: "Count each whitespace-separated token carefully, including hyphenated-forms and contractions like don't."?
-->
11

## case_10
How many times does the digit '1' appear in the number 11121131114111151116111171111811119?
-->
27

## case_11
How many consonants (non-vowels, a-z only) are in the phrase "strengths crypts rhythms"? Ignore spaces.
-->
21

## case_12
How many times does the sequence "ab" appear in "ababababababa"? Count overlapping occurrences.
-->
6

## case_13
How many uppercase letters are in "HeLLo WoRLd FrOm HeRe AND NoW"?
-->
15

## case_14
How many distinct letters appear in the word "subdermatoglyphic"?
-->
17

## case_15
How many times does the letter 'a' appear in "abracadabra banana cabana anagram"?
-->
14
