---
name: Multi-Step State Tracking
description: Track evolving state through many steps with mutations
type: qa
weight: 1.0
metadata:
  optional_period: true
---

# Problem

Track the state precisely through all steps and give the final answer.

# Test Cases

## case_1
A bank account starts at $100. Transactions in order: +$50, -$30, +$20, -$60, +$15, -$45, +$80, -$25. What is the final balance?
-->
$105
105

## case_2
An array starts as [3, 1, 4, 1, 5, 9, 2, 6]. Perform these operations in order:
1. Sort ascending
2. Remove the last element
3. Insert 7 at index 2 (0-indexed)
4. Remove the element at index 0 (0-indexed)
What is the resulting array?
-->
[1, 7, 2, 3, 4, 5, 6]

## case_3
A variable x starts at 1. Apply these operations in order: x = x + 3, x = x * 2, x = x - 5, x = x * x, x = x mod 10. What is x?
-->
9

## case_4
A HashMap starts empty. Apply operations: put(a,1), put(b,2), put(c,3), put(a,4), delete(b), put(d,5), put(c,6). What are the final key-value pairs?
-->
{a:4, c:6, d:5}
a=4, c=6, d=5

## case_5
A string starts as "HELLO". Apply operations: lowercase, reverse, capitalize first letter, append " world", insert "!" immediately after the fifth character. What is the result?
-->
Olleh! world

## case_6
A priority queue (min-heap) starts empty. Operations: insert(5), insert(3), insert(8), extract_min(), insert(1), insert(4), extract_min(), extract_min(). What values were extracted in order?
-->
3, 1, 4

## case_7
A 2D point starts at (0,0). Movements: right 3, up 4, left 1, down 2, right 5, up 1. What is the Manhattan distance from the start?
-->
10
