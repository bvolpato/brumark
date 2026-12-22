---
name: Expert XL Register Machine A
description: Trace larger repeated modular register programs
type: qa
weight: 30.0
---

# Problem

Execute program sequentially for given number of rounds. Every arithmetic update is reduced modulo `mod`. `addmul` sets dst to dst + source * amount. `xoradd` sets dst to (dst XOR source) + amount. `squareadd` sets dst to dst*dst + source + amount. `swap` exchanges listed registers. `rotate` changes values at listed `(first, second, third)` registers to their old `(second, third, first)` values. Return registers sorted by name as `A=...;B=...`.

# Test Cases

## case_1
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "amount": 27,
      "dst": "B",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 37,
      "dst": "E",
      "op": "squareadd",
      "source": "B"
    },
    {
      "amount": 44,
      "dst": "F",
      "op": "squareadd",
      "source": "B"
    },
    {
      "amount": 4,
      "dst": "C",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 18,
      "dst": "D",
      "op": "addmul",
      "source": "F"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "E"
    },
    {
      "amount": 40,
      "dst": "A",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 27,
      "dst": "E",
      "op": "xoradd",
      "source": "A"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 18,
      "dst": "E",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 14,
      "dst": "E",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "E"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "A",
        "D"
      ]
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
      "amount": 20,
      "dst": "B",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 45,
      "dst": "F",
      "op": "addmul",
      "source": "E"
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "B",
        "D"
      ]
    },
    {
      "amount": 13,
      "dst": "A",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 38,
      "dst": "B",
      "op": "addmul",
      "source": "D"
    },
    {
      "amount": 35,
      "dst": "E",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 28,
      "dst": "A",
      "op": "addmul",
      "source": "E"
    },
    {
      "amount": 41,
      "dst": "D",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 43,
      "dst": "F",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 25,
      "dst": "A",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 15,
      "dst": "A",
      "op": "squareadd",
      "source": "D"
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
      "amount": 42,
      "dst": "C",
      "op": "squareadd",
      "source": "F"
    }
  ],
  "registers": {
    "A": 571,
    "B": 67,
    "C": 409,
    "D": 813,
    "E": 570,
    "F": 356
  },
  "rounds": 9
}
```
-->
A=116;B=388;C=456;D=831;E=585;F=583

## case_2
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "left": "F",
      "op": "swap",
      "right": "C"
    },
    {
      "amount": 5,
      "dst": "D",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 27,
      "dst": "E",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 22,
      "dst": "F",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 15,
      "dst": "C",
      "op": "xoradd",
      "source": "B"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "F"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "F"
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "C",
        "D"
      ]
    },
    {
      "amount": 33,
      "dst": "F",
      "op": "squareadd",
      "source": "C"
    },
    {
      "left": "F",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 13,
      "dst": "B",
      "op": "xoradd",
      "source": "D"
    },
    {
      "left": "F",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 24,
      "dst": "C",
      "op": "addmul",
      "source": "E"
    },
    {
      "amount": 22,
      "dst": "D",
      "op": "xoradd",
      "source": "E"
    },
    {
      "amount": 20,
      "dst": "B",
      "op": "xoradd",
      "source": "D"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 11,
      "dst": "E",
      "op": "addmul",
      "source": "D"
    },
    {
      "amount": 12,
      "dst": "F",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 37,
      "dst": "C",
      "op": "xoradd",
      "source": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "D",
        "F"
      ]
    },
    {
      "amount": 22,
      "dst": "D",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 16,
      "dst": "C",
      "op": "squareadd",
      "source": "D"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "D",
        "B"
      ]
    },
    {
      "amount": 46,
      "dst": "A",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 46,
      "dst": "D",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 23,
      "dst": "B",
      "op": "xoradd",
      "source": "C"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "B"
    }
  ],
  "registers": {
    "A": 686,
    "B": 637,
    "C": 620,
    "D": 891,
    "E": 341,
    "F": 966
  },
  "rounds": 10
}
```
-->
A=788;B=592;C=745;D=823;E=379;F=22

## case_3
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "left": "F",
      "op": "swap",
      "right": "C"
    },
    {
      "amount": 16,
      "dst": "B",
      "op": "addmul",
      "source": "A"
    },
    {
      "amount": 11,
      "dst": "C",
      "op": "squareadd",
      "source": "E"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 4,
      "dst": "E",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 29,
      "dst": "B",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 23,
      "dst": "E",
      "op": "xoradd",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "B",
        "F"
      ]
    },
    {
      "left": "E",
      "op": "swap",
      "right": "C"
    },
    {
      "amount": 11,
      "dst": "E",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 47,
      "dst": "E",
      "op": "addmul",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "C",
        "D"
      ]
    },
    {
      "amount": 38,
      "dst": "B",
      "op": "xoradd",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "A",
        "D"
      ]
    },
    {
      "amount": 20,
      "dst": "C",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 13,
      "dst": "D",
      "op": "xoradd",
      "source": "C"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 36,
      "dst": "F",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 7,
      "dst": "F",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 40,
      "dst": "E",
      "op": "squareadd",
      "source": "A"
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
      "amount": 19,
      "dst": "C",
      "op": "xoradd",
      "source": "D"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 5,
      "dst": "D",
      "op": "xoradd",
      "source": "E"
    },
    {
      "amount": 18,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "F",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 3,
      "dst": "B",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 30,
      "dst": "A",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 3,
      "dst": "C",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 7,
      "dst": "D",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 24,
      "dst": "F",
      "op": "squareadd",
      "source": "D"
    }
  ],
  "registers": {
    "A": 591,
    "B": 523,
    "C": 160,
    "D": 212,
    "E": 73,
    "F": 918
  },
  "rounds": 11
}
```
-->
A=902;B=625;C=249;D=977;E=667;F=928
