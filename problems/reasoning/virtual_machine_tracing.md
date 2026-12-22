---
name: Custom Virtual Machine Tracing
description: Execute a made-up assembly language in your head and output the final registry state
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

You are given a program in a custom assembly language. There are 4 registers: R1, R2, R3, R4. All registers start at 0.
Instruction set:
- SET Rx V: Set register Rx to integer value V.
- ADD Rx Ry: Add the value of Ry to Rx.
- SUB Rx Ry: Subtract the value of Ry from Rx.
- MUL Rx Y: Multiply Rx by integer value or register Y.
- JIZ Rx L: Jump to instruction line L (1-indexed) if Rx is exactly 0.
- JMP L: Jump to instruction line L unconditionally.
- SWP Rx Ry: Swap the values of Rx and Ry.

Trace the program line by line. Output only the final value of the requested register, as a single integer.

# Test Cases

## case_1
1. SET R1 4
2. SET R2 0
3. SET R3 3
4. ADD R2 R1
5. SET R4 1
6. SUB R3 R4
7. JIZ R3 9
8. JMP 4
9. SUB R1 R4
10. JIZ R1 12
11. JMP 3
12. MUL R2 2
What is the final value of R2?
-->
60

## case_2
1. SET R1 8
2. SET R2 2
3. SET R3 5
4. SET R4 1
5. ADD R2 R3
6. SWP R2 R3
7. SUB R1 R4
8. JIZ R1 10
9. JMP 5
10. SUB R3 R2
What is the final value of R3?
-->
81

## case_3
1. SET R1 6
2. SET R2 1
3. SET R3 0
4. SET R4 1
5. MUL R2 3
6. ADD R3 R2
7. SUB R1 R4
8. JIZ R1 10
9. JMP 5
10. SUB R3 R2
What is the final value of R3?
-->
363

## case_4
1. SET R1 7
2. SET R2 1
3. SET R3 0
4. SET R4 1
5. MUL R2 R1
6. ADD R3 R2
7. SUB R1 R4
8. JIZ R1 10
9. JMP 5
10. SWP R2 R3
11. SUB R2 R3
What is the final value of R2?
-->
8659

## case_5
1. SET R1 5
2. SET R2 0
3. SET R3 0
4. SET R4 1
5. ADD R3 R4
6. ADD R2 R3
7. SUB R1 R4
8. JIZ R1 10
9. JMP 5
10. MUL R2 R3
11. ADD R2 R1
What is the final value of R2?
-->
75

## case_6
1. SET R1 10
2. SET R2 1
3. SET R3 0
4. SET R4 2
5. ADD R3 R2
6. MUL R2 R4
7. SUB R1 R4
8. JIZ R1 10
9. JMP 5
10. SWP R2 R3
11. SUB R2 R3
What is the final value of R2?
-->
-1

## case_7
1. SET R1 3
2. SET R2 2
3. SET R3 1
4. SET R4 0
5. MUL R3 R2
6. ADD R4 R3
7. SUB R1 R3
8. JIZ R1 11
9. SWP R1 R2
10. JMP 5
11. ADD R4 R2
What is the final value of R4?
-->
5

## case_8
1. SET R1 5
2. SET R2 11
3. SET R3 1
4. SET R4 0
5. SUB R1 R3
6. ADD R4 R2
7. ADD R2 R3
8. JIZ R1 10
9. JMP 5
10. JIZ R1 12
11. SET R4 999
12. MUL R4 2
13. SUB R4 R2
What is the final value of R4?
-->
114
