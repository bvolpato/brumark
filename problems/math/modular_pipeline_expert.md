---
name: Expert Modular Pipeline
description: Evaluate long modular arithmetic pipelines
type: qa
weight: 15.0
---

# Problem

Start with `start`. Apply each step then reduce modulo `mod`. `mul_add`: value*factor+amount. `square_add`: value*value+amount. `pow_add`: value**power+amount. `invert_add`: modular inverse of value (use 1 if value is 0) plus amount. Return final integer.

# Test Cases

## case_1
Process this input:
```json
{
  "mod": 1009,
  "start": 264,
  "steps": [
    {
      "amount": 20,
      "factor": 23,
      "op": "invert_add",
      "power": 5
    },
    {
      "amount": 5,
      "factor": 20,
      "op": "mul_add",
      "power": 7
    },
    {
      "amount": 18,
      "factor": 9,
      "op": "pow_add",
      "power": 5
    },
    {
      "amount": 25,
      "factor": 14,
      "op": "square_add",
      "power": 7
    },
    {
      "amount": 2,
      "factor": 16,
      "op": "invert_add",
      "power": 2
    },
    {
      "amount": 4,
      "factor": 23,
      "op": "mul_add",
      "power": 7
    },
    {
      "amount": 32,
      "factor": 11,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 4,
      "factor": 24,
      "op": "invert_add",
      "power": 6
    },
    {
      "amount": 21,
      "factor": 16,
      "op": "pow_add",
      "power": 7
    },
    {
      "amount": 36,
      "factor": 29,
      "op": "invert_add",
      "power": 3
    },
    {
      "amount": 1,
      "factor": 19,
      "op": "square_add",
      "power": 3
    },
    {
      "amount": 39,
      "factor": 26,
      "op": "square_add",
      "power": 6
    },
    {
      "amount": 36,
      "factor": 3,
      "op": "pow_add",
      "power": 7
    },
    {
      "amount": 6,
      "factor": 22,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 15,
      "factor": 3,
      "op": "mul_add",
      "power": 4
    },
    {
      "amount": 31,
      "factor": 21,
      "op": "pow_add",
      "power": 3
    },
    {
      "amount": 27,
      "factor": 23,
      "op": "square_add",
      "power": 2
    },
    {
      "amount": 37,
      "factor": 3,
      "op": "mul_add",
      "power": 2
    }
  ]
}
```
-->
550

## case_2
Process this input:
```json
{
  "mod": 1013,
  "start": 869,
  "steps": [
    {
      "amount": 22,
      "factor": 28,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 13,
      "factor": 11,
      "op": "pow_add",
      "power": 2
    },
    {
      "amount": 46,
      "factor": 19,
      "op": "mul_add",
      "power": 4
    },
    {
      "amount": 11,
      "factor": 11,
      "op": "invert_add",
      "power": 5
    },
    {
      "amount": 13,
      "factor": 6,
      "op": "invert_add",
      "power": 2
    },
    {
      "amount": 15,
      "factor": 25,
      "op": "mul_add",
      "power": 6
    },
    {
      "amount": 2,
      "factor": 21,
      "op": "mul_add",
      "power": 7
    },
    {
      "amount": 44,
      "factor": 20,
      "op": "square_add",
      "power": 7
    },
    {
      "amount": 26,
      "factor": 10,
      "op": "square_add",
      "power": 4
    },
    {
      "amount": 40,
      "factor": 15,
      "op": "mul_add",
      "power": 6
    },
    {
      "amount": 29,
      "factor": 2,
      "op": "mul_add",
      "power": 3
    },
    {
      "amount": 21,
      "factor": 11,
      "op": "pow_add",
      "power": 3
    },
    {
      "amount": 44,
      "factor": 26,
      "op": "pow_add",
      "power": 5
    },
    {
      "amount": 51,
      "factor": 21,
      "op": "mul_add",
      "power": 3
    },
    {
      "amount": 1,
      "factor": 12,
      "op": "square_add",
      "power": 4
    },
    {
      "amount": 40,
      "factor": 8,
      "op": "mul_add",
      "power": 6
    },
    {
      "amount": 51,
      "factor": 13,
      "op": "pow_add",
      "power": 5
    },
    {
      "amount": 4,
      "factor": 9,
      "op": "invert_add",
      "power": 5
    },
    {
      "amount": 18,
      "factor": 19,
      "op": "square_add",
      "power": 3
    },
    {
      "amount": 26,
      "factor": 25,
      "op": "pow_add",
      "power": 4
    }
  ]
}
```
-->
837

## case_3
Process this input:
```json
{
  "mod": 1019,
  "start": 384,
  "steps": [
    {
      "amount": 20,
      "factor": 5,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 35,
      "factor": 10,
      "op": "square_add",
      "power": 5
    },
    {
      "amount": 35,
      "factor": 25,
      "op": "pow_add",
      "power": 2
    },
    {
      "amount": 27,
      "factor": 10,
      "op": "pow_add",
      "power": 4
    },
    {
      "amount": 37,
      "factor": 9,
      "op": "square_add",
      "power": 4
    },
    {
      "amount": 46,
      "factor": 26,
      "op": "pow_add",
      "power": 3
    },
    {
      "amount": 10,
      "factor": 9,
      "op": "mul_add",
      "power": 7
    },
    {
      "amount": 47,
      "factor": 27,
      "op": "square_add",
      "power": 3
    },
    {
      "amount": 37,
      "factor": 2,
      "op": "mul_add",
      "power": 4
    },
    {
      "amount": 18,
      "factor": 23,
      "op": "pow_add",
      "power": 2
    },
    {
      "amount": 24,
      "factor": 28,
      "op": "square_add",
      "power": 4
    },
    {
      "amount": 9,
      "factor": 24,
      "op": "square_add",
      "power": 4
    },
    {
      "amount": 51,
      "factor": 25,
      "op": "invert_add",
      "power": 2
    },
    {
      "amount": 6,
      "factor": 19,
      "op": "pow_add",
      "power": 7
    },
    {
      "amount": 40,
      "factor": 10,
      "op": "square_add",
      "power": 2
    },
    {
      "amount": 33,
      "factor": 3,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 48,
      "factor": 14,
      "op": "square_add",
      "power": 4
    },
    {
      "amount": 3,
      "factor": 19,
      "op": "pow_add",
      "power": 3
    },
    {
      "amount": 10,
      "factor": 19,
      "op": "invert_add",
      "power": 2
    },
    {
      "amount": 13,
      "factor": 15,
      "op": "pow_add",
      "power": 7
    },
    {
      "amount": 37,
      "factor": 19,
      "op": "pow_add",
      "power": 4
    },
    {
      "amount": 50,
      "factor": 17,
      "op": "square_add",
      "power": 6
    }
  ]
}
```
-->
621

## case_4
Process this input:
```json
{
  "mod": 1021,
  "start": 990,
  "steps": [
    {
      "amount": 6,
      "factor": 13,
      "op": "invert_add",
      "power": 5
    },
    {
      "amount": 32,
      "factor": 27,
      "op": "pow_add",
      "power": 7
    },
    {
      "amount": 11,
      "factor": 29,
      "op": "mul_add",
      "power": 2
    },
    {
      "amount": 21,
      "factor": 9,
      "op": "invert_add",
      "power": 3
    },
    {
      "amount": 43,
      "factor": 8,
      "op": "pow_add",
      "power": 2
    },
    {
      "amount": 13,
      "factor": 3,
      "op": "pow_add",
      "power": 3
    },
    {
      "amount": 23,
      "factor": 12,
      "op": "mul_add",
      "power": 2
    },
    {
      "amount": 16,
      "factor": 5,
      "op": "mul_add",
      "power": 5
    },
    {
      "amount": 10,
      "factor": 15,
      "op": "mul_add",
      "power": 3
    },
    {
      "amount": 4,
      "factor": 20,
      "op": "mul_add",
      "power": 2
    },
    {
      "amount": 46,
      "factor": 28,
      "op": "pow_add",
      "power": 2
    },
    {
      "amount": 45,
      "factor": 25,
      "op": "mul_add",
      "power": 7
    },
    {
      "amount": 50,
      "factor": 13,
      "op": "mul_add",
      "power": 4
    },
    {
      "amount": 47,
      "factor": 7,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 9,
      "factor": 12,
      "op": "invert_add",
      "power": 4
    },
    {
      "amount": 18,
      "factor": 12,
      "op": "pow_add",
      "power": 4
    },
    {
      "amount": 27,
      "factor": 22,
      "op": "square_add",
      "power": 2
    },
    {
      "amount": 18,
      "factor": 15,
      "op": "pow_add",
      "power": 3
    },
    {
      "amount": 16,
      "factor": 9,
      "op": "pow_add",
      "power": 5
    },
    {
      "amount": 17,
      "factor": 5,
      "op": "invert_add",
      "power": 7
    },
    {
      "amount": 10,
      "factor": 13,
      "op": "invert_add",
      "power": 2
    },
    {
      "amount": 50,
      "factor": 8,
      "op": "square_add",
      "power": 6
    },
    {
      "amount": 43,
      "factor": 28,
      "op": "pow_add",
      "power": 5
    },
    {
      "amount": 37,
      "factor": 10,
      "op": "invert_add",
      "power": 7
    }
  ]
}
```
-->
370
