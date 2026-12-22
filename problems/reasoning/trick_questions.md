---
name: Careful Reading
description: Questions designed to catch shallow pattern matching and reward exact interpretation
type: qa
weight: 4
metadata:
  case_insensitive: true
---

# Problem

Answer each question carefully. Report only the requested value.

# Test Cases

## case_1
Start with 48 marbles. Give away all but 17 of them, then receive 6 more marbles. How many marbles do you have?
-->
23

## case_2
The values 3, 6, 12, and 24 are written on a board. Report the number of values written, not their sum.
-->
4

## case_3
Nine players each play every other player exactly once. How many games are played?
-->
36

## case_4
Folders A through E contain different reports. Move A's report to an empty temporary folder, move E's report to A, move C's report to E, then move the temporary report to C. Which folder now contains the report that started in C?
-->
E

## case_5
A clock chimes the hour number, repeating after 12. How many total chimes occur from noon through 3 PM inclusive?
-->
18

## case_6
A walker moves 3 blocks north, 4 east, 3 south, then 4 west. Report displacement from the starting point in blocks, not distance walked.
-->
0

## case_7
A queue begins with Priya immediately ahead of Luis, who is immediately ahead of Mei. Omar joins immediately behind Priya. Who is now immediately behind Priya?
-->
Omar

## case_8
At 23:50, a timer starts for 35 minutes. What time does it end? Use 24-hour HH:MM format.
-->
00:25

## case_9
A report has 120 records. 45 are flagged red, 38 are flagged blue, and 17 have both flags. How many records have at least one of those flags?
-->
66

## case_10
Five identical machines each make 5 widgets every 5 minutes. How many widgets does one machine make in 20 minutes?
-->
20

## case_11
Six closed boxes contain exactly one prize total. You open box 2 and box 5; both are empty. How many unopened boxes could still contain the prize?
-->
4

## case_12
Lines of a document are numbered from 1 through 120. How many digit 1s appear in the line numbers?
-->
53

## case_13
A register starts at 7. Double it, add 11, subtract 3, then report the value before the final instruction to multiply it by 5.
-->
22

## case_14
A list starts as [A, B, C, D, E]. Swap positions 2 and 5, then rotate the list one position right. Which letter is in position 3?
-->
E
