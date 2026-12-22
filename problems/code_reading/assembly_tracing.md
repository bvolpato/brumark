---
name: Assembly Register Tracing
description: Trace simplified assembly instructions to determine register values
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Trace each assembly program and give the requested register value at the end.

# Test Cases

## case_1
```
MOV R0, 13
MOV R1, 7
MOV R2, 4
MUL R0, R1
SUB R0, R2
SHL R0, 2
XOR R0, 0x5A
```
What is R0?
-->
262

## case_2
```
MOV R0, 1
MOV R1, 8
LOOP:
  MUL R0, R1
  SUB R1, 1
  JNZ R1, LOOP
```
What is R0?
-->
40320

## case_3
```
MOV R0, 0
MOV R1, 1
; Repeat 14 times:
;   R2 = R0, R0 = R0 + R1, R1 = R2
```
After 14 iterations of the Fibonacci step, what is R0?
-->
377

## case_4
```
MOV R0, 0xB6D
AND R0, 0x3FF
XOR R0, 0x155
SHL R0, 2
OR  R0, 0x003
```
What is R0 in decimal?
-->
2275

## case_5
```
MOV R0, 1071
MOV R1, 462
LOOP:
  REM R2, R0, R1
  MOV R0, R1
  MOV R1, R2
  JNZ R1, LOOP
```
What is R0?
-->
21

## case_6
```
MOV R0, 1
MOV R1, 9
MOV R2, 3
LOOP:
  MUL R0, R2
  SUB R1, 1
  JNZ R1, LOOP
```
What is R0?
-->
19683
