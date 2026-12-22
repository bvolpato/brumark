---
name: Expert Transaction Trace
description: Trace nested transaction commits and rollbacks
type: qa
weight: 15.0
---

# Problem

Start with initial mapping. Process operations sequentially. `begin` pushes snapshot. `commit` discards top snapshot while keeping current state. `rollback` restores and discards top snapshot. `add`, `set`, and `swap` mutate current state. Return keys sorted as `A=...;B=...`.

# Test Cases

## case_1
Process this input:
```json
{
  "initial": {
    "A": 17,
    "B": 7,
    "C": 12,
    "D": 20,
    "E": 16
  },
  "operations": [
    {
      "key": "D",
      "op": "add",
      "value": 1
    },
    {
      "op": "begin"
    },
    {
      "key": "A",
      "op": "add",
      "value": -3
    },
    {
      "key": "C",
      "op": "add",
      "value": 7
    },
    {
      "op": "begin"
    },
    {
      "key": "C",
      "op": "add",
      "value": 1
    },
    {
      "op": "begin"
    },
    {
      "key": "D",
      "op": "set",
      "value": 29
    },
    {
      "key": "C",
      "op": "set",
      "value": -12
    },
    {
      "key": "B",
      "op": "add",
      "value": -8
    },
    {
      "key": "E",
      "op": "add",
      "value": 1
    },
    {
      "key": "A",
      "op": "set",
      "value": -13
    },
    {
      "key": "A",
      "op": "set",
      "value": 20
    },
    {
      "left": "D",
      "op": "swap",
      "right": "A"
    },
    {
      "key": "A",
      "op": "set",
      "value": 20
    },
    {
      "op": "begin"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    },
    {
      "key": "B",
      "op": "set",
      "value": 6
    },
    {
      "key": "A",
      "op": "add",
      "value": 13
    },
    {
      "op": "commit"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "C"
    },
    {
      "op": "begin"
    },
    {
      "op": "commit"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "E"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "B"
    },
    {
      "key": "D",
      "op": "set",
      "value": -15
    },
    {
      "op": "begin"
    },
    {
      "key": "E",
      "op": "set",
      "value": 1
    },
    {
      "key": "A",
      "op": "set",
      "value": 12
    },
    {
      "op": "commit"
    },
    {
      "key": "D",
      "op": "add",
      "value": 11
    },
    {
      "key": "D",
      "op": "add",
      "value": 12
    },
    {
      "key": "D",
      "op": "add",
      "value": 2
    },
    {
      "op": "rollback"
    },
    {
      "op": "commit"
    },
    {
      "op": "rollback"
    }
  ]
}
```
-->
A=17;B=7;C=12;D=21;E=16

## case_2
Process this input:
```json
{
  "initial": {
    "A": 2,
    "B": 18,
    "C": 6,
    "D": 18,
    "E": 3
  },
  "operations": [
    {
      "key": "B",
      "op": "add",
      "value": -4
    },
    {
      "key": "A",
      "op": "add",
      "value": -3
    },
    {
      "key": "B",
      "op": "add",
      "value": -2
    },
    {
      "key": "D",
      "op": "add",
      "value": -8
    },
    {
      "key": "D",
      "op": "set",
      "value": -9
    },
    {
      "left": "D",
      "op": "swap",
      "right": "B"
    },
    {
      "key": "E",
      "op": "set",
      "value": 19
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    },
    {
      "key": "B",
      "op": "add",
      "value": -9
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    },
    {
      "key": "E",
      "op": "set",
      "value": -4
    },
    {
      "op": "begin"
    },
    {
      "key": "B",
      "op": "add",
      "value": -8
    },
    {
      "left": "A",
      "op": "swap",
      "right": "C"
    },
    {
      "op": "begin"
    },
    {
      "key": "C",
      "op": "set",
      "value": -4
    },
    {
      "key": "E",
      "op": "add",
      "value": -9
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "key": "B",
      "op": "set",
      "value": 12
    },
    {
      "key": "E",
      "op": "set",
      "value": 24
    },
    {
      "key": "C",
      "op": "set",
      "value": -15
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "key": "A",
      "op": "add",
      "value": -6
    },
    {
      "key": "C",
      "op": "add",
      "value": -5
    },
    {
      "op": "rollback"
    },
    {
      "key": "B",
      "op": "add",
      "value": 4
    },
    {
      "key": "C",
      "op": "add",
      "value": 10
    },
    {
      "key": "E",
      "op": "add",
      "value": 2
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "key": "A",
      "op": "add",
      "value": 8
    },
    {
      "key": "D",
      "op": "set",
      "value": 3
    },
    {
      "op": "rollback"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "E"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "C"
    },
    {
      "op": "commit"
    },
    {
      "op": "rollback"
    },
    {
      "op": "rollback"
    },
    {
      "op": "rollback"
    },
    {
      "op": "commit"
    },
    {
      "op": "rollback"
    }
  ]
}
```
-->
A=-1;B=-18;C=6;D=12;E=-4

## case_3
Process this input:
```json
{
  "initial": {
    "A": 11,
    "B": 19,
    "C": 11,
    "D": 1,
    "E": 1
  },
  "operations": [
    {
      "key": "C",
      "op": "add",
      "value": 0
    },
    {
      "op": "begin"
    },
    {
      "key": "D",
      "op": "set",
      "value": 7
    },
    {
      "key": "C",
      "op": "set",
      "value": -3
    },
    {
      "op": "commit"
    },
    {
      "key": "C",
      "op": "set",
      "value": -13
    },
    {
      "key": "A",
      "op": "set",
      "value": -12
    },
    {
      "key": "B",
      "op": "add",
      "value": 9
    },
    {
      "key": "B",
      "op": "add",
      "value": 9
    },
    {
      "left": "D",
      "op": "swap",
      "right": "A"
    },
    {
      "key": "A",
      "op": "set",
      "value": 15
    },
    {
      "key": "B",
      "op": "add",
      "value": 11
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "key": "C",
      "op": "add",
      "value": 9
    },
    {
      "op": "begin"
    },
    {
      "op": "rollback"
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "B"
    },
    {
      "op": "begin"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "C"
    },
    {
      "op": "begin"
    },
    {
      "key": "C",
      "op": "set",
      "value": 14
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "C"
    },
    {
      "key": "C",
      "op": "add",
      "value": 10
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "op": "commit"
    },
    {
      "key": "A",
      "op": "set",
      "value": -4
    },
    {
      "op": "begin"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "A"
    },
    {
      "op": "commit"
    },
    {
      "key": "B",
      "op": "add",
      "value": 7
    },
    {
      "key": "E",
      "op": "add",
      "value": -3
    },
    {
      "op": "begin"
    },
    {
      "key": "C",
      "op": "set",
      "value": -15
    },
    {
      "key": "A",
      "op": "add",
      "value": 4
    },
    {
      "op": "begin"
    },
    {
      "op": "rollback"
    },
    {
      "op": "commit"
    },
    {
      "op": "commit"
    },
    {
      "op": "rollback"
    },
    {
      "op": "commit"
    },
    {
      "op": "commit"
    },
    {
      "op": "rollback"
    }
  ]
}
```
-->
A=15;B=48;C=-13;D=-12;E=1

## case_4
Process this input:
```json
{
  "initial": {
    "A": 9,
    "B": 19,
    "C": 5,
    "D": 2,
    "E": 1
  },
  "operations": [
    {
      "key": "E",
      "op": "set",
      "value": 3
    },
    {
      "key": "A",
      "op": "add",
      "value": -4
    },
    {
      "key": "C",
      "op": "add",
      "value": -9
    },
    {
      "key": "C",
      "op": "set",
      "value": 9
    },
    {
      "key": "E",
      "op": "add",
      "value": 6
    },
    {
      "key": "A",
      "op": "add",
      "value": 6
    },
    {
      "key": "D",
      "op": "set",
      "value": -9
    },
    {
      "key": "C",
      "op": "set",
      "value": -6
    },
    {
      "key": "C",
      "op": "add",
      "value": -6
    },
    {
      "key": "A",
      "op": "set",
      "value": 4
    },
    {
      "left": "D",
      "op": "swap",
      "right": "C"
    },
    {
      "key": "E",
      "op": "add",
      "value": -4
    },
    {
      "op": "begin"
    },
    {
      "key": "C",
      "op": "set",
      "value": -4
    },
    {
      "key": "C",
      "op": "add",
      "value": 1
    },
    {
      "key": "A",
      "op": "add",
      "value": -5
    },
    {
      "op": "begin"
    },
    {
      "key": "A",
      "op": "add",
      "value": -4
    },
    {
      "op": "begin"
    },
    {
      "op": "commit"
    },
    {
      "op": "rollback"
    },
    {
      "key": "D",
      "op": "set",
      "value": 17
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "key": "A",
      "op": "add",
      "value": 6
    },
    {
      "op": "begin"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "E"
    },
    {
      "key": "E",
      "op": "add",
      "value": 0
    },
    {
      "op": "begin"
    },
    {
      "key": "A",
      "op": "set",
      "value": -12
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "op": "begin"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "B"
    },
    {
      "key": "B",
      "op": "set",
      "value": -9
    },
    {
      "op": "begin"
    },
    {
      "key": "B",
      "op": "add",
      "value": 11
    },
    {
      "key": "D",
      "op": "set",
      "value": -2
    },
    {
      "op": "commit"
    },
    {
      "key": "E",
      "op": "add",
      "value": 4
    },
    {
      "op": "rollback"
    },
    {
      "op": "rollback"
    },
    {
      "key": "C",
      "op": "add",
      "value": 11
    },
    {
      "op": "rollback"
    },
    {
      "op": "rollback"
    },
    {
      "op": "rollback"
    },
    {
      "op": "rollback"
    }
  ]
}
```
-->
A=4;B=19;C=-9;D=-12;E=5
