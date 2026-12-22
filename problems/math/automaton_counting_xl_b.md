---
name: Expert XL Automaton Counting B
description: Count larger constrained binary languages exactly
type: qa
weight: 30.0
metadata:
  scoring: exact
---

# Problem

Count binary strings of exact `length` that start with `prefix`, end with `suffix`, contain exact `ones` one-bits, contain none of listed forbidden substrings, and never contain run longer than `max_run`. Return the exact count as a decimal numeral using digits only. Do not return code, a formula, a coefficient expression, or an unevaluated sum.

# Test Cases

## case_1
Process this input:
```json
{
  "forbidden": [
    "0000",
    "1111",
    "010101"
  ],
  "length": 70,
  "max_run": 3,
  "ones": 34,
  "prefix": "110",
  "suffix": "001"
}
```
-->
2809989524317697

## case_2
Process this input:
```json
{
  "forbidden": [
    "000",
    "1111",
    "10101"
  ],
  "length": 74,
  "max_run": 3,
  "ones": 37,
  "prefix": "10",
  "suffix": "011"
}
```
-->
19006499895442

## case_3
Process this input:
```json
{
  "forbidden": [
    "0000",
    "111",
    "10001"
  ],
  "length": 78,
  "max_run": 3,
  "ones": 40,
  "prefix": "011",
  "suffix": "010"
}
```
-->
117294662135860
