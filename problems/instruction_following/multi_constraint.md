---
name: Multi-Constraint Instruction Following
description: Follow multiple simultaneous strict constraints that conflict with natural
  generation
type: qa
weight: 10.0
metadata:
  scoring: judge
  judge_accuracy_threshold: 0.8
  optional_period: true
  judge_task: Follow instructions precisely, meeting ALL specified constraints (word
    count, format, content requirements)
---

# Problem

Follow each instruction set EXACTLY. Failure on any constraint means failure.

# Test Cases

## case_1
From `bark, book, cold, lamp, moon, play, tree`, select every word that has exactly 4 letters, contains exactly one vowel from `a, e, i, o, u`, does NOT repeat any letter, and starts with a letter alphabetically before `m`. Sort alphabetically, convert to uppercase, and join with `|`.
-->
BARK|COLD|LAMP

## case_2
Start with `constraint`. Convert to uppercase, remove every vowel from `A, E, I, O, U`, reverse the remaining characters, and wrap the result in square brackets.
-->
[TNRTSNC]

## case_3
From `2, 3, 5, 7, 11, 13, 17, 19, 23, 29`, select the unique set of exactly 5 distinct prime numbers whose sum is exactly 43. Sort ascending and join with `+`.
-->
3+5+7+11+17

## case_4
From `amber, cobalt, ivory, olive, umber, cyan, gold`, select every word that does NOT contain `e`, does NOT start with a vowel, and has at least 4 letters. Sort alphabetically and join with `/`.
-->
cobalt/cyan/gold

## case_5
From `Chile, China, Egypt, Ghana, India, Italy, Japan, Kenya, Libya, Nepal, Qatar, Spain`, select every country whose English name has exactly 5 letters, contains no repeated letter, and does NOT contain `a`. Sort reverse-alphabetically, convert to uppercase, and join with `;`.
-->
EGYPT;CHILE
