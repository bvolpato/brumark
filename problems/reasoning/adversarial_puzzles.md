---
name: Self-Referential and Adversarial
description: Problems designed to exploit common LLM biases and errors
type: qa
weight: 4
metadata:
  case_insensitive: true
---

# Problem

Answer each question carefully. Many of these are designed to be tricky. Output only the answer.

# Test Cases

## case_1
How many lowercase `a` characters appear in the quoted phrase `"an adaptable analyst audits anomalous data"`?
-->
11

## case_2
If every integer from 1 through 50000 is written in decimal, how many times is digit `7` written?
-->
20000

## case_3
A sensor and a cable cost $3.70 total. The sensor costs $2.90 more than the cable. How much does the cable cost?
-->
$0.40

## case_4
Seven machines make 21 widgets in 9 minutes at a constant per-machine rate. How many minutes do 35 machines need to make 210 widgets?
-->
18

## case_5
A culture triples in size every day. It fills a container on day 20. On which day was the container exactly one ninth full?
-->
18

## case_6
A survey has 60 participants. Thirty-five use product A, 28 use product B, and 17 use both. A report adds 35+28 and claims 63 participants use at least one product. How many participants actually use neither product?
-->
14

## case_7
A token starts in box 4. Swap box contents in order: `(4,9), (2,7), (9,1), (1,6), (6,3), (8,5)`. Which box ends with the token?
-->
3

## case_8
A cube is painted on all 6 outer faces, then cut into 7x7x7 equal small cubes. How many small cubes have exactly 2 painted faces?
-->
60

## case_9
A robot climbs 7 meters each day and slips 4 meters each night, except it stops slipping once it reaches the top. How many days does it need to reach the top of a 31-meter shaft?
-->
9

## case_10
How many axis-aligned squares of all sizes are in a 15x12 grid of unit squares?
-->
884

## case_11
A drawer contains socks in 5 colors. What is the minimum number of socks you must take without looking to guarantee at least 4 socks of one color?
-->
16

## case_12
A line starts as `A, B, C, D, E, F, G, H`. Move F to the front, swap zero-based indices 2 and 6, rotate right by 3 positions, then delete zero-based index 4. What is the final order?
-->
E, B, H, F, G, C, D

## case_13
What date is exactly 1000 days after 2024-02-27? Use YYYY-MM-DD format.
-->
2026-11-23

## case_14
You take the first of 7 doses immediately and each later dose exactly 45 minutes after the previous one. How much time elapses between the first and final dose?
-->
4 hours 30 minutes
270 minutes

## case_15
A 5-bit unsigned counter starts at binary `10110`. Add 13 modulo 32, then XOR the result with binary `00111`. What is the final decimal value?
-->
4
