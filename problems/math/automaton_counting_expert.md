---
name: Expert Automaton Counting
description: Count constrained binary strings exactly
type: qa
weight: 15.0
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
    "000",
    "1111"
  ],
  "length": 28,
  "max_run": 3,
  "ones": 13,
  "prefix": "10",
  "suffix": "01"
}
```
-->
25556

## case_2
Process this input:
```json
{
  "forbidden": [
    "000",
    "111",
    "10101"
  ],
  "length": 31,
  "max_run": 2,
  "ones": 15,
  "prefix": "01",
  "suffix": "10"
}
```
-->
19400

## case_3
Process this input:
```json
{
  "forbidden": [
    "0000",
    "1111",
    "01010"
  ],
  "length": 34,
  "max_run": 3,
  "ones": 17,
  "prefix": "110",
  "suffix": "001"
}
```
-->
1490453

## case_4
Process this input:
```json
{
  "forbidden": [
    "0000",
    "1111",
    "10001"
  ],
  "length": 36,
  "max_run": 3,
  "ones": 16,
  "prefix": "101",
  "suffix": "010"
}
```
-->
209111
