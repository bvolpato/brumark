---
name: Process Simulation
description: Simulate multi-step processes with state tracking
type: qa
weight: 0.5
metadata:
  optional_period: true
---

# Problem

Simulate each process precisely and give the final answer.

# Test Cases

## case_1
Tower of Hanoi: You have 3 pegs (A, B, C) and 3 disks (1=smallest, 3=largest), all starting on peg A. What is the minimum number of moves to get all disks to peg C?
-->
7

## case_2
You have a Turing machine tape with: [1, 0, 1, 1, 0]. The head starts at position 0, moving right. Rules: If reading 1, write 0 and move right. If reading 0, write 1 and move right. What does the tape look like after one complete pass (5 steps)?
-->
0, 1, 0, 0, 1
[0, 1, 0, 0, 1]

## case_3
A stack starts empty. Operations: push(3), push(7), pop(), push(1), push(4), pop(), pop(). What value is left on the stack?
-->
3

## case_4
A queue starts empty. Operations: enqueue(A), enqueue(B), dequeue(), enqueue(C), enqueue(D), dequeue(), dequeue(). What element is at the front of the queue?
-->
D

## case_5
Conway's Game of Life: a 5x5 grid with only 3 live cells at positions (1,2), (2,2), (3,2) (a vertical blinker). After exactly 1 step, what are the positions of the live cells?
-->
(2,1), (2,2), (2,3)
(2, 1), (2, 2), (2, 3)
