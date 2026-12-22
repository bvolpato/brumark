---
name: Expert XL Register Machine B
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
      "amount": 44,
      "dst": "B",
      "op": "xoradd",
      "source": "F"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "E"
    },
    {
      "op": "rotate",
      "registers": [
        "F",
        "C",
        "B"
      ]
    },
    {
      "amount": 16,
      "dst": "B",
      "op": "xoradd",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "F",
        "D"
      ]
    },
    {
      "amount": 23,
      "dst": "E",
      "op": "squareadd",
      "source": "A"
    },
    {
      "amount": 15,
      "dst": "F",
      "op": "addmul",
      "source": "D"
    },
    {
      "left": "C",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 40,
      "dst": "F",
      "op": "squareadd",
      "source": "D"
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
      "op": "rotate",
      "registers": [
        "A",
        "B",
        "C"
      ]
    },
    {
      "amount": 42,
      "dst": "F",
      "op": "squareadd",
      "source": "E"
    },
    {
      "left": "F",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 26,
      "dst": "A",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 14,
      "dst": "B",
      "op": "xoradd",
      "source": "E"
    },
    {
      "amount": 18,
      "dst": "B",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 38,
      "dst": "B",
      "op": "addmul",
      "source": "A"
    },
    {
      "amount": 26,
      "dst": "C",
      "op": "xoradd",
      "source": "A"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 9,
      "dst": "A",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 14,
      "dst": "D",
      "op": "addmul",
      "source": "E"
    },
    {
      "amount": 40,
      "dst": "B",
      "op": "squareadd",
      "source": "C"
    },
    {
      "amount": 37,
      "dst": "B",
      "op": "xoradd",
      "source": "F"
    },
    {
      "amount": 46,
      "dst": "A",
      "op": "addmul",
      "source": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "C",
        "B"
      ]
    },
    {
      "amount": 33,
      "dst": "F",
      "op": "addmul",
      "source": "E"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "C"
    },
    {
      "amount": 29,
      "dst": "B",
      "op": "xoradd",
      "source": "F"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "B",
        "A"
      ]
    },
    {
      "amount": 14,
      "dst": "D",
      "op": "xoradd",
      "source": "C"
    }
  ],
  "registers": {
    "A": 705,
    "B": 371,
    "C": 100,
    "D": 625,
    "E": 326,
    "F": 979
  },
  "rounds": 10
}
```
-->
A=261;B=872;C=447;D=162;E=138;F=408

## case_2
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "amount": 26,
      "dst": "B",
      "op": "xoradd",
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
      "amount": 42,
      "dst": "B",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 15,
      "dst": "A",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 29,
      "dst": "D",
      "op": "xoradd",
      "source": "B"
    },
    {
      "amount": 20,
      "dst": "D",
      "op": "addmul",
      "source": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "A",
        "E"
      ]
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "F",
        "E"
      ]
    },
    {
      "amount": 26,
      "dst": "D",
      "op": "squareadd",
      "source": "F"
    },
    {
      "amount": 44,
      "dst": "A",
      "op": "squareadd",
      "source": "B"
    },
    {
      "amount": 35,
      "dst": "D",
      "op": "squareadd",
      "source": "F"
    },
    {
      "amount": 31,
      "dst": "C",
      "op": "squareadd",
      "source": "D"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "A",
        "E"
      ]
    },
    {
      "left": "D",
      "op": "swap",
      "right": "B"
    },
    {
      "amount": 29,
      "dst": "A",
      "op": "squareadd",
      "source": "D"
    },
    {
      "amount": 4,
      "dst": "F",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 15,
      "dst": "A",
      "op": "xoradd",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "A",
        "D",
        "E"
      ]
    },
    {
      "left": "D",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 8,
      "dst": "E",
      "op": "xoradd",
      "source": "A"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "C",
        "B"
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
      "amount": 36,
      "dst": "C",
      "op": "squareadd",
      "source": "F"
    },
    {
      "amount": 43,
      "dst": "D",
      "op": "xoradd",
      "source": "C"
    },
    {
      "amount": 14,
      "dst": "B",
      "op": "xoradd",
      "source": "E"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "F"
    },
    {
      "left": "B",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 46,
      "dst": "A",
      "op": "squareadd",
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
    },
    {
      "left": "A",
      "op": "swap",
      "right": "B"
    }
  ],
  "registers": {
    "A": 831,
    "B": 442,
    "C": 394,
    "D": 932,
    "E": 128,
    "F": 504
  },
  "rounds": 11
}
```
-->
A=893;B=516;C=620;D=964;E=232;F=430

## case_3
Process this input:
```json
{
  "mod": 997,
  "program": [
    {
      "amount": 3,
      "dst": "E",
      "op": "squareadd",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "F",
        "D"
      ]
    },
    {
      "left": "F",
      "op": "swap",
      "right": "A"
    },
    {
      "amount": 26,
      "dst": "B",
      "op": "squareadd",
      "source": "E"
    },
    {
      "left": "A",
      "op": "swap",
      "right": "E"
    },
    {
      "amount": 39,
      "dst": "D",
      "op": "addmul",
      "source": "F"
    },
    {
      "op": "rotate",
      "registers": [
        "D",
        "A",
        "F"
      ]
    },
    {
      "left": "C",
      "op": "swap",
      "right": "D"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "D"
    },
    {
      "amount": 27,
      "dst": "B",
      "op": "squareadd",
      "source": "C"
    },
    {
      "op": "rotate",
      "registers": [
        "E",
        "D",
        "A"
      ]
    },
    {
      "left": "A",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 35,
      "dst": "A",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 4,
      "dst": "E",
      "op": "xoradd",
      "source": "B"
    },
    {
      "op": "rotate",
      "registers": [
        "B",
        "C",
        "E"
      ]
    },
    {
      "left": "A",
      "op": "swap",
      "right": "E"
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
      "amount": 39,
      "dst": "A",
      "op": "addmul",
      "source": "E"
    },
    {
      "amount": 12,
      "dst": "A",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 36,
      "dst": "D",
      "op": "addmul",
      "source": "B"
    },
    {
      "amount": 22,
      "dst": "C",
      "op": "xoradd",
      "source": "D"
    },
    {
      "amount": 9,
      "dst": "F",
      "op": "addmul",
      "source": "C"
    },
    {
      "left": "D",
      "op": "swap",
      "right": "C"
    },
    {
      "amount": 36,
      "dst": "E",
      "op": "squareadd",
      "source": "F"
    },
    {
      "amount": 5,
      "dst": "A",
      "op": "addmul",
      "source": "C"
    },
    {
      "amount": 14,
      "dst": "F",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 38,
      "dst": "D",
      "op": "squareadd",
      "source": "E"
    },
    {
      "amount": 26,
      "dst": "F",
      "op": "squareadd",
      "source": "D"
    },
    {
      "op": "rotate",
      "registers": [
        "C",
        "B",
        "D"
      ]
    },
    {
      "amount": 33,
      "dst": "D",
      "op": "addmul",
      "source": "E"
    },
    {
      "amount": 9,
      "dst": "C",
      "op": "xoradd",
      "source": "E"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "F"
    },
    {
      "left": "E",
      "op": "swap",
      "right": "F"
    },
    {
      "amount": 11,
      "dst": "E",
      "op": "xoradd",
      "source": "D"
    }
  ],
  "registers": {
    "A": 116,
    "B": 248,
    "C": 342,
    "D": 106,
    "E": 319,
    "F": 58
  },
  "rounds": 12
}
```
-->
A=112;B=453;C=264;D=933;E=979;F=168
