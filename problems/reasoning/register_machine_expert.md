---
name: Expert Register Machine
description: Trace repeated modular register mutations
type: qa
weight: 15.0
---

# Problem

Execute program sequentially for given number of rounds. Every arithmetic update is reduced modulo `mod`. `addmul` sets dst to dst + source * amount. `xoradd` sets dst to (dst XOR source) + amount. `squareadd` sets dst to dst*dst + source + amount. `swap` exchanges listed registers. `rotate` changes values at listed `(first, second, third)` registers to their old `(second, third, first)` values. Return registers sorted by name as `A=...;B=...`.

# Test Cases

## case_1
Process this input:
```json
{
  "mod": 97,
  "program": [
    {
      "amount": 6,
      "dst": "C",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 15,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 12,
      "dst": "A",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 2,
      "dst": "D",
      "op": "xoradd",
      "source": "B"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 13,
      "dst": "D",
      "op": "xoradd",
      "source": "B"
    },
    {
      "amount": 19,
      "dst": "C",
      "op": "squareadd",
      "source": "B"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 15,
      "dst": "A",
      "op": "squareadd",
      "source": "D"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "A",
        "B"
      ]
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "A",
        "C"
      ]
    },
    {
      "amount": 8,
      "dst": "D",
      "op": "xoradd",
      "source": "C"
    }
  ],
  "registers": {
    "A": 25,
    "B": 9,
    "C": 87,
    "D": 21
  },
  "rounds": 5
}
```
-->
A=21;B=84;C=3;D=37

## case_2
Process this input:
```json
{
  "mod": 97,
  "program": [
    {
      "amount": 16,
      "dst": "D",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 16,
      "dst": "A",
      "op": "squareadd",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "A",
        "C",
        "D"
      ]
    },
    {
      "amount": 6,
      "dst": "D",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 14,
      "dst": "B",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 19,
      "dst": "C",
      "op": "squareadd",
      "source": "B"
    },
    {
      "amount": 2,
      "dst": "B",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 16,
      "dst": "A",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 4,
      "dst": "B",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 17,
      "dst": "D",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 2,
      "dst": "A",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 14,
      "dst": "C",
      "op": "xoradd",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "A",
        "D",
        "C"
      ]
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    }
  ],
  "registers": {
    "A": 50,
    "B": 44,
    "C": 83,
    "D": 88
  },
  "rounds": 6
}
```
-->
A=32;B=83;C=11;D=50

## case_3
Process this input:
```json
{
  "mod": 97,
  "program": [
    {
      "amount": 19,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "D",
        "C"
      ]
    },
    {
      "amount": 7,
      "dst": "C",
      "op": "xoradd",
      "source": "B"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "A",
        "B"
      ]
    },
    {
      "amount": 17,
      "dst": "D",
      "op": "squareadd",
      "source": "C"
    },
    {
      "amount": 10,
      "dst": "B",
      "op": "addmul",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "C",
        "A"
      ]
    },
    {
      "amount": 17,
      "dst": "D",
      "op": "addmul",
      "source": "B"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 9,
      "dst": "D",
      "op": "addmul",
      "source": "A"
    },
    {
      "amount": 10,
      "dst": "C",
      "op": "addmul",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "A",
        "B"
      ]
    },
    {
      "amount": 8,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    }
  ],
  "registers": {
    "A": 26,
    "B": 56,
    "C": 17,
    "D": 17
  },
  "rounds": 7
}
```
-->
A=33;B=50;C=20;D=60

## case_4
Process this input:
```json
{
  "mod": 97,
  "program": [
    {
      "op": "rotate",
      "registers": [
        "A",
        "B",
        "D"
      ]
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "B",
        "A"
      ]
    },
    {
      "amount": 15,
      "dst": "D",
      "op": "squareadd",
      "source": "C"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 17,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 19,
      "dst": "C",
      "op": "xoradd",
      "source": "B"
    },
    {
      "amount": 10,
      "dst": "C",
      "op": "addmul",
      "source": "A"
    },
    {
      "amount": 18,
      "dst": "D",
      "op": "addmul",
      "source": "A"
    },
    {
      "amount": 9,
      "dst": "D",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 6,
      "dst": "C",
      "op": "addmul",
      "source": "B"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "D",
        "A"
      ]
    },
    {
      "amount": 12,
      "dst": "B",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 4,
      "dst": "C",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 17,
      "dst": "D",
      "op": "addmul",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "B",
        "D"
      ]
    }
  ],
  "registers": {
    "A": 73,
    "B": 47,
    "C": 38,
    "D": 86
  },
  "rounds": 8
}
```
-->
A=69;B=74;C=21;D=11
