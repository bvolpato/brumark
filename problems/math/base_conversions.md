---
name: Base Conversions
description: Convert between binary, octal, decimal, and hexadecimal with arithmetic
type: qa
weight: 4
---

# Problem

Perform the requested base conversion or arithmetic. Output only the final answer.

# Test Cases

## case_1
Convert binary `1101011010111` to decimal.
-->
6871

## case_2
Convert decimal `123456` to binary.
-->
11110001001000000

## case_3
Convert hexadecimal `DEADBEEF` to decimal.
-->
3735928559

## case_4
Convert decimal `1048575` to hexadecimal.
-->
FFFFF

## case_5
Add binary numbers `10110101101` and `11001110111`. Give the result in binary.
-->
110000100100

## case_6
Convert octal `7654321` to decimal.
-->
2054353

## case_7
Convert decimal `123456` to octal.
-->
361100

## case_8
What is `0xBEEF + 0xCAFE` in hexadecimal? You may include or omit the `0x` prefix.
-->
189ED | 0x189ED | 0X189ED

## case_9
Convert binary `101101111000111100001111` to hexadecimal.
-->
B78F0F

## case_10
What is the binary representation of decimal `65535`?
-->
1111111111111111

## case_11
Multiply binary numbers `101101` and `11011`. Give the result in binary.
-->
10010111111

## case_12
Convert hexadecimal `C0FFEE` to binary, preserving leading zeroes within its 6 hexadecimal digits.
-->
110000001111111111101110

## case_13
What is `0x1A3 + 0xB7F + 0xC05` in decimal?
-->
6439

## case_14
Convert decimal `999999` to octal.
-->
3641077

## case_15
What is the hexadecimal representation of binary `1101 1110 1010 1101 1011 1110 1110 1111`?
-->
DEADBEEF
