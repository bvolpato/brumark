---
name: Advanced State Graph Navigation
description: Mental simulation of massive interconnected graph nodes
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Navigate the directed state graph and output your final position. There are 26 nodes, labeled A to Z.
The transitions are defined mathematically:
- Rule 1: If you are currently on a vowel (A, E, I, O, U), move forward in the alphabet by EXACTLY the current step number (e.g. if you are on A at step 1, move to B). If this lands on another vowel, move forward 1 more step.
- Rule 2: If you are currently on a consonant, and the step number is EVEN, move backward 3 steps in the alphabet. If the step number is ODD, move forward 2 steps in the alphabet.
(Wrap around the alphabet if you pass Z or go backwards past A).

# Test Cases

## case_1
Start from A. Follow the rules for exactly 37 steps. What letter are you on?
-->
R

## case_2
Start from Z. Follow the rules for exactly 52 steps. What letter are you on?
-->
J

## case_3
Start from E. Follow the rules for exactly 29 steps. What letter are you on?
-->
E

## case_4
Start from M. Follow the rules for exactly 44 steps. What letter are you on?
-->
P

## case_5
Start from O. Follow the rules for exactly 63 steps. What letter are you on?
-->
Z

## case_6
Start from U. Follow the rules for exactly 81 steps. What letter are you on?
-->
L
