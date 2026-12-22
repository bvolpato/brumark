---
name: Working Memory Challenge
description: Track many variables and state changes simultaneously
type: qa
weight: 5
---

# Problem

Track all variables carefully and provide the final answer. Output only the answer.

# Test Cases

## case_1
Alice has 12 apples, Bob has 7, and Carol has 4. Alice gives 5 to Bob. Bob gives 3 to Carol. Carol gives 6 to Alice. Alice eats 2. Bob gives 4 to Alice. Carol eats 1. What are the final `(Alice, Bob, Carol)` counts?
-->
(15, 5, 0)

## case_2
Start with A=2, B=5, C=7, D=11. Execute sequentially: A=A+B; B=B+C; C=C+D-A; D=D+B-C; A=A+D. What is A+B+C+D?
-->
54

## case_3
A train leaves Station X at 8:00 AM traveling 72 mph toward Station Y, 522 miles away. Another train leaves Station Y at 9:15 AM traveling 90 mph toward Station X. At what time do they meet?
-->
11:55 AM

## case_4
Start with line `A, B, C, D, E, F, G`. Swap B and F. Move the item currently at index 4 to the front. Rotate right by 2 positions. Delete the item at index 3. Insert H at index 2. What is the final order?
-->
B, G, H, E, F, C, D

## case_5
x=137. Subtract 29, multiply by 3, add 54, integer-divide by 6, multiply by 5, then subtract 17. What is x?
-->
298

## case_6
A store sells three items at $4.75 each, five items at $2.40 each, and two items at $7.25 each. Apply a 15% discount, then 8% tax on the discounted price. What is the final charge rounded to the nearest cent?
-->
$37.41

## case_7
A sequence starts with a(1)=3 and a(2)=8. For n>=3, a(n)=(2*a(n-1)+a(n-2)) mod 1000. What is a(15)?
-->
639

## case_8
Start with score=12. Process dice rolls `5, 2, 6, 3, 4, 1` in order. For each roll: if it is greater than 4, add three times the roll; otherwise if it is even, double the current score; otherwise subtract the roll. What is the final score?
-->
137

## case_9
Eight boxes are numbered 1-8. Box 2 contains a red ball. Swap contents in order: (2,7), (1,4), (7,5), (5,8), (3,6), (8,1). Which box finally contains the red ball?
-->
1

## case_10
Multiply matrices `[[2,1,3],[0,4,5],[7,2,1]]` and `[[1,2,0],[3,1,4],[2,5,6]]`. What is the element in row 2, column 3 using 1-indexed coordinates?
-->
46

## case_11
Start with `INSTRUMENT`. Reverse, lowercase, remove the first 2 characters, replace every `n` with uppercase `N`, rotate right by 3 characters, then append `!`. What is the result?
-->
sNiemurt!

## case_12
A 16-seed tournament starts with matches `1v16, 2v15, 3v14, 4v13, 5v12, 6v11, 7v10, 8v9`. Seed 16 upsets seed 1 in round one. In every other match, including later rounds, the lower-numbered remaining seed wins. Adjacent winners in the listed bracket order play each other next. Which seed wins the tournament?
-->
2
