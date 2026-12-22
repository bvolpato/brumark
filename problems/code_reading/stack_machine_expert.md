---
name: Expert Stack Machine Trace
description: Trace long stack mutation programs
type: qa
weight: 15.0
---

# Problem

Start with listed stack bottom-to-top. Process tokens sequentially. `push`, `dup`, `swap`, `rot` (a,b,c becomes b,c,a), and `mod` mutate stack. `add`, `mul`, and `xor` pop right then left and push result. Return final stack bottom-to-top comma-separated.

# Test Cases

## case_1
Process this input:
```json
{
  "stack": [
    9,
    2,
    5,
    6,
    7
  ],
  "tokens": [
    {
      "op": "mul"
    },
    {
      "op": "push",
      "value": 26
    },
    {
      "op": "mul"
    },
    {
      "op": "mod",
      "value": 19
    },
    {
      "op": "swap"
    },
    {
      "op": "rot"
    },
    {
      "op": "mul"
    },
    {
      "op": "push",
      "value": 28
    },
    {
      "op": "xor"
    },
    {
      "op": "mul"
    },
    {
      "op": "mul"
    },
    {
      "op": "push",
      "value": 27
    },
    {
      "op": "mod",
      "value": 17
    },
    {
      "op": "swap"
    },
    {
      "op": "mul"
    },
    {
      "op": "mod",
      "value": 10
    },
    {
      "op": "mod",
      "value": 8
    },
    {
      "op": "push",
      "value": 20
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 12
    },
    {
      "op": "add"
    },
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 13
    },
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 16
    },
    {
      "op": "mod",
      "value": 16
    },
    {
      "op": "push",
      "value": 22
    },
    {
      "op": "add"
    },
    {
      "op": "mod",
      "value": 10
    },
    {
      "op": "push",
      "value": 19
    },
    {
      "op": "xor"
    },
    {
      "op": "dup"
    }
  ]
}
```
-->
32,6,27,27

## case_2
Process this input:
```json
{
  "stack": [
    5,
    18,
    11,
    13,
    8
  ],
  "tokens": [
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 19
    },
    {
      "op": "dup"
    },
    {
      "op": "dup"
    },
    {
      "op": "dup"
    },
    {
      "op": "push",
      "value": 14
    },
    {
      "op": "xor"
    },
    {
      "op": "swap"
    },
    {
      "op": "xor"
    },
    {
      "op": "rot"
    },
    {
      "op": "mul"
    },
    {
      "op": "dup"
    },
    {
      "op": "push",
      "value": 9
    },
    {
      "op": "add"
    },
    {
      "op": "mod",
      "value": 3
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 4
    },
    {
      "op": "xor"
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 27
    },
    {
      "op": "add"
    },
    {
      "op": "mod",
      "value": 17
    },
    {
      "op": "mod",
      "value": 15
    },
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 4
    },
    {
      "op": "mod",
      "value": 15
    },
    {
      "op": "push",
      "value": 21
    },
    {
      "op": "push",
      "value": 11
    },
    {
      "op": "mod",
      "value": 19
    },
    {
      "op": "add"
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 27
    },
    {
      "op": "push",
      "value": 8
    },
    {
      "op": "mul"
    }
  ]
}
```
-->
5,18,11,13,8,1,33,216

## case_3
Process this input:
```json
{
  "stack": [
    4,
    18,
    7,
    9,
    13
  ],
  "tokens": [
    {
      "op": "dup"
    },
    {
      "op": "xor"
    },
    {
      "op": "swap"
    },
    {
      "op": "swap"
    },
    {
      "op": "dup"
    },
    {
      "op": "add"
    },
    {
      "op": "add"
    },
    {
      "op": "swap"
    },
    {
      "op": "dup"
    },
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 12
    },
    {
      "op": "mod",
      "value": 15
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 19
    },
    {
      "op": "mul"
    },
    {
      "op": "push",
      "value": 28
    },
    {
      "op": "add"
    },
    {
      "op": "mod",
      "value": 9
    },
    {
      "op": "dup"
    },
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 11
    },
    {
      "op": "dup"
    },
    {
      "op": "push",
      "value": 27
    },
    {
      "op": "mul"
    },
    {
      "op": "mod",
      "value": 7
    },
    {
      "op": "dup"
    },
    {
      "op": "push",
      "value": 22
    },
    {
      "op": "push",
      "value": 5
    },
    {
      "op": "swap"
    },
    {
      "op": "add"
    },
    {
      "op": "swap"
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 26
    },
    {
      "op": "mul"
    },
    {
      "op": "push",
      "value": 21
    },
    {
      "op": "mul"
    }
  ]
}
```
-->
4,18,9,7,1,1,1,6,15834

## case_4
Process this input:
```json
{
  "stack": [
    15,
    18,
    12,
    7,
    1
  ],
  "tokens": [
    {
      "op": "swap"
    },
    {
      "op": "push",
      "value": 23
    },
    {
      "op": "push",
      "value": 29
    },
    {
      "op": "dup"
    },
    {
      "op": "mod",
      "value": 6
    },
    {
      "op": "add"
    },
    {
      "op": "xor"
    },
    {
      "op": "rot"
    },
    {
      "op": "swap"
    },
    {
      "op": "swap"
    },
    {
      "op": "dup"
    },
    {
      "op": "mul"
    },
    {
      "op": "push",
      "value": 20
    },
    {
      "op": "push",
      "value": 25
    },
    {
      "op": "push",
      "value": 17
    },
    {
      "op": "xor"
    },
    {
      "op": "rot"
    },
    {
      "op": "swap"
    },
    {
      "op": "dup"
    },
    {
      "op": "xor"
    },
    {
      "op": "push",
      "value": 5
    },
    {
      "op": "xor"
    },
    {
      "op": "mod",
      "value": 6
    },
    {
      "op": "rot"
    },
    {
      "op": "mul"
    },
    {
      "op": "mod",
      "value": 17
    },
    {
      "op": "xor"
    },
    {
      "op": "xor"
    },
    {
      "op": "mul"
    },
    {
      "op": "mod",
      "value": 15
    },
    {
      "op": "push",
      "value": 15
    },
    {
      "op": "mul"
    },
    {
      "op": "mod",
      "value": 10
    },
    {
      "op": "push",
      "value": 5
    },
    {
      "op": "add"
    },
    {
      "op": "mod",
      "value": 7
    },
    {
      "op": "push",
      "value": 28
    },
    {
      "op": "mod",
      "value": 12
    }
  ]
}
```
-->
15,18,12,5,4
