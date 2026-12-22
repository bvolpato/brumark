---
name: Bit Manipulation
description: Binary operations, bit twiddling, and mask operations
type: qa
weight: 4
---

# Problem

Perform each bitwise operation and give the result. Output only the final answer.

# Test Cases

## case_1
What is `0xB6D AND 0x7F3` in decimal?
-->
865

## case_2
What is `0xB6D OR 0x7F3` in decimal?
-->
4095

## case_3
What is `0xB6D XOR 0x7F3` in decimal?
-->
3230

## case_4
What is bitwise NOT `0x035` for a 12-bit unsigned integer? Give the decimal result.
-->
4042

## case_5
Left shift `0x2D` by 7 positions. What is the decimal result?
-->
5760

## case_6
Right shift `0xFEDC` by 5 positions. What is the decimal result?
-->
2038

## case_7
How many 1-bits are in the 32-bit representation of `0xF0F0F00F`?
-->
16

## case_8
What is `0b110101101 AND 0b101111011` in binary?
-->
100101001

## case_9
What is `0b110101101 OR 0b101111011` in binary?
-->
111111111

## case_10
What single power of 2 is closest to `123456`?
-->
131072
131072 (2^17)
2^17
2**17
2¹⁷

## case_11
What is `(1 << 18) OR (1 << 7) OR (1 << 2)` in decimal?
-->
262276

## case_12
Is `786432` a power of 2?
-->
No
false

## case_13
What is `0xDEADBEEF AND 0x00FF0F0F` in hexadecimal?
-->
0xAD0E0F

## case_14
Starting from decimal `45`, toggle bits 0, 3, and 5 (0-indexed from right). What is the decimal result?
-->
4

## case_15
Starting with `n=0b11101000`, apply `n = n & (n-1)` twice. What is the final decimal value?
-->
192
