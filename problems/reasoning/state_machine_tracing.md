---
name: State Machine Tracing
description: Track complex state through multi-step operations
type: qa
weight: 5
---

# Problem

Trace through each step-by-step process and determine the final state. Output only the answer.

# Test Cases

## case_1
Start with list `[9, 4, 7, 1, 8, 2, 6, 3, 5]`. Perform exactly two complete left-to-right passes of bubble sort. What is the resulting list?
-->
[4, 1, 7, 2, 6, 3, 5, 8, 9]

## case_2
A stack starts empty. Perform in order: push(4), push(7), push(1), pop(), push(9), push(3), pop(), push(8), pop(), push(2), pop(). What remains bottom-to-top?
-->
[4, 7, 9]

## case_3
A queue starts empty. Perform: enqueue(A), enqueue(B), enqueue(C), dequeue(), enqueue(D), dequeue(), enqueue(E), enqueue(F), dequeue(), enqueue(G), dequeue(). What remains front-to-back?
-->
[E, F, G]

## case_4
Insert into a binary search tree in order: `12, 5, 18, 2, 9, 15, 19, 7, 11, 14, 16`. What is its pre-order traversal?
-->
12, 5, 2, 9, 7, 11, 18, 15, 14, 16, 19

## case_5
Start with `ABCDEFGHIJ`. Swap indices 0 and 9, swap indices 2 and 7, reverse the whole string, then rotate left by 3 characters. What is the final string?
-->
GFEDHBJAIC

## case_6
A hash map uses `key mod 11`. Insert keys `10, 21, 32, 43, 54, 65, 76, 18, 29, 40, 51`. Which bucket has the most keys, and how many keys does it contain? Use `bucket=count`.
-->
10=7 | bucket10=7 | bucket 10=7

## case_7
A register starts at 7. Perform: MULTIPLY 4, ADD 18, SUBTRACT 9, MULTIPLY 3, integer-DIVIDE by 5, ADD 11, MOD 17. What is the final value?
-->
16

## case_8
Apply ROT13 to: `State Machines Rotate Carefully`
-->
Fgngr Znpuvarf Ebgngr Pnershyyl

## case_9
Start with matrix `[[1,2,3],[4,5,6],[7,8,9]]`. Transpose it, multiply element-wise by `[[2,1,0],[1,3,1],[0,1,2]]`, then rotate the resulting matrix 90 degrees clockwise. What is the final matrix?
-->
[[0,2,2],[6,15,4],[18,8,0]]

## case_10
A Turing machine has states `{A, B, C, HALT}` and tape alphabet `{0, 1}`. Rules: `(A,0)->write 1,move R,goto B`; `(A,1)->write 0,move R,goto A`; `(B,0)->write 1,move L,goto A`; `(B,1)->write 0,move R,goto C`; `(C,0)->write 1,move R,goto C`; `(C,1)->write 1,move R,goto HALT`. Start in state A at the leftmost cell of tape `000101`. What is the tape when it halts?
-->
001011

## case_11
You have min-heap `[1,4,3,8,9,7,6,15,12]`. Insert 2, then 5, then 0. What is the heap array afterward?
-->
[0,2,1,8,4,3,6,15,12,9,5,7]

## case_12
Start with `a=2, b=3`. Repeat 10 times: `temp=a+2*b; a=b; b=temp`. What are final `(a, b)`?
-->
(9104, 21979)
