---
name: Expert XL Register Machine C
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
      "left": "D",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 28,
      "dst": "B",
      "op": "squareadd",
      "source": "C"
    },
    {
      "amount": 32,
      "dst": "E",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 41,
      "dst": "B",
      "op": "addmul",
      "source": "D"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "E"
    },
    {
      "amount": 22,
      "dst": "F",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "E",
        "F"
      ]
    },
    {
      "amount": 19,
      "dst": "D",
      "op": "squareadd",
      "source": "C"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "A"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "C"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 20,
      "dst": "A",
      "op": "addmul",
      "source": "D"
    },
    {
      "amount": 36,
      "dst": "D",
      "op": "xoradd",
      "source": "B"
    },
    {
      "amount": 33,
      "dst": "A",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 32,
      "dst": "F",
      "op": "xoradd",
      "source": "A"
    },
    {
      "amount": 33,
      "dst": "F",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 27,
      "dst": "D",
      "op": "addmul",
      "source": "F"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "C",
        "D"
      ]
    },
    {
      "amount": 41,
      "dst": "E",
      "op": "addmul",
      "source": "F"
    },
    {
      "amount": 37,
      "dst": "A",
      "op": "xoradd",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "F",
        "E"
      ]
    },
    {
      "amount": 32,
      "dst": "D",
      "op": "squareadd",
      "source": "C"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "E"
    },
    {
      "amount": 31,
      "dst": "C",
      "op": "xoradd",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "B",
        "E"
      ]
    },
    {
      "amount": 34,
      "dst": "E",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 6,
      "dst": "B",
      "op": "addmul",
      "source": "D"
    },
    {
      "amount": 35,
      "dst": "A",
      "op": "squareadd",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "A",
        "D"
      ]
    },
    {
      "amount": 15,
      "dst": "D",
      "op": "addmul",
      "source": "A"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "E"
    },
    {
      "amount": 6,
      "dst": "E",
      "op": "xoradd",
      "source": "D"
    }
  ],
  "registers": {
    "A": 492,
    "B": 8,
    "C": 411,
    "D": 216,
    "E": 399,
    "F": 904
  },
  "rounds": 11
}
```
-->
A=948;B=501;C=661;D=153;E=750;F=936

## case_2
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "amount": 46,
      "dst": "E",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 11,
      "dst": "D",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 5,
      "dst": "E",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 36,
      "dst": "B",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 41,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "B",
        "C"
      ]
    },
    {
      "amount": 11,
      "dst": "E",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 19,
      "dst": "A",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 7,
      "dst": "C",
      "op": "xoradd",
      "source": "E"
    },
    {
      "left": "F",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 27,
      "dst": "E",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 12,
      "dst": "A",
      "op": "xoradd",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "F",
        "C"
      ]
    },
    {
      "left": "A",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 13,
      "dst": "E",
      "op": "squareadd",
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
        "E",
        "D",
        "B"
      ]
    },
    {
      "amount": 43,
      "dst": "B",
      "op": "squareadd",
      "source": "C"
    },
    {
      "amount": 28,
      "dst": "E",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 17,
      "dst": "E",
      "op": "squareadd",
      "source": "C"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 18,
      "dst": "F",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "C"
    },
    {
      "amount": 31,
      "dst": "C",
      "op": "addmul",
      "source": "E"
    },
    {
      "amount": 27,
      "dst": "C",
      "op": "squareadd",
      "source": "F"
    },
    {
      "amount": 13,
      "dst": "F",
      "op": "xoradd",
      "source": "B"
    },
    {
      "amount": 23,
      "dst": "E",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 41,
      "dst": "F",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 5,
      "dst": "F",
      "op": "xoradd",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "F",
        "B",
        "A"
      ]
    },
    {
      "left": "D",
      "op": "swap",
      "right": "E"
    },
    {
      "amount": 3,
      "dst": "C",
      "op": "squareadd",
      "source": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "E",
        "F"
      ]
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "F",
        "C"
      ]
    }
  ],
  "registers": {
    "A": 762,
    "B": 532,
    "C": 367,
    "D": 941,
    "E": 307,
    "F": 50
  },
  "rounds": 12
}
```
-->
A=23;B=118;C=164;D=819;E=557;F=887

## case_3
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "op": "rotate",
      "registers": [
        "F",
        "E",
        "A"
      ]
    },
    {
      "amount": 24,
      "dst": "B",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 16,
      "dst": "D",
      "op": "squareadd",
      "source": "C"
    },
    {
      "amount": 12,
      "dst": "E",
      "op": "addmul",
      "source": "B"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 35,
      "dst": "B",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 39,
      "dst": "F",
      "op": "addmul",
      "source": "A"
    },
    {
      "amount": 13,
      "dst": "F",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 41,
      "dst": "F",
      "op": "addmul",
      "source": "E"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 15,
      "dst": "E",
      "op": "xoradd",
      "source": "F"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "F"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "B",
        "E"
      ]
    },
    {
      "left": "F",
      "op": "swap",
      "right": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "E",
        "F"
      ]
    },
    {
      "amount": 46,
      "dst": "B",
      "op": "addmul",
      "source": "F"
    },
    {
      "amount": 19,
      "dst": "A",
      "op": "squareadd",
      "source": "C"
    },
    {
      "amount": 44,
      "dst": "F",
      "op": "squareadd",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "A",
        "E",
        "F"
      ]
    },
    {
      "amount": 43,
      "dst": "A",
      "op": "addmul",
      "source": "B"
    },
    {
      "left": "F",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 15,
      "dst": "F",
      "op": "xoradd",
      "source": "A"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 22,
      "dst": "C",
      "op": "xoradd",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "E",
        "B"
      ]
    },
    {
      "amount": 7,
      "dst": "B",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 46,
      "dst": "A",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 36,
      "dst": "E",
      "op": "squareadd",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "B",
        "F"
      ]
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "C",
        "F"
      ]
    },
    {
      "left": "B",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 26,
      "dst": "C",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 16,
      "dst": "A",
      "op": "squareadd",
      "source": "B"
    },
    {
      "amount": 32,
      "dst": "F",
      "op": "xoradd",
      "source": "B"
    },
    {
      "amount": 12,
      "dst": "A",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 6,
      "dst": "C",
      "op": "addmul",
      "source": "B"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "D"
    }
  ],
  "registers": {
    "A": 329,
    "B": 648,
    "C": 734,
    "D": 657,
    "E": 267,
    "F": 951
  },
  "rounds": 13
}
```
-->
A=893;B=826;C=906;D=886;E=393;F=516
