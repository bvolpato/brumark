---
name: ASCII Art Reading
description: Read and interpret ASCII art representations
type: qa
weight: 0.5
metadata:
  optional_period: true
---

# Problem

Read the ASCII art and answer the question.

# Test Cases

## case_1
How many X's are in this 5x5 grid?
O X O X O
X O X O X
O X O X O
X O X O X
O X O X O
-->
12

## case_2
What shape has 4 rows: row 1 has 1 star, row 2 has 3 stars, row 3 has 5 stars, row 4 has 7 stars (all centered)?
-->
triangle
Triangle
pyramid
Pyramid

## case_3
Count the total number of '#' characters in the following 3 lines: "##--##", "--##--", "##--##"
-->
10

## case_4
In a 3x3 tic-tac-toe board: X O X / O X O / X O X. How many X's are there?
-->
5

## case_5
A 4x4 grid is filled: row 1 = "ABCD", row 2 = "EFGH", row 3 = "IJKL", row 4 = "MNOP". What letter is at row 3, column 2?
-->
J
