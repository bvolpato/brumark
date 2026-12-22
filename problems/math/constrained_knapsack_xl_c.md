---
name: Expert XL Constrained Knapsack C
description: Optimize larger two-capacity selections with dependencies and exclusions
type: qa
weight: 30.0
---

# Problem

Choose subset of items maximizing total value while weight and volume stay within capacities. Exclusion pairs cannot both be selected. If item appears as dependency-map key, selecting it requires mapped item. On value tie choose lexicographically smallest sorted item-name tuple. Return `value=...;items=A,B,...`.

# Test Cases

## case_1
Process this input:
```json
{
  "capacity": {
    "volume": 54,
    "weight": 61
  },
  "dependencies": {
    "K": "C",
    "M": "I",
    "O": "H",
    "Q": "F",
    "S": "E"
  },
  "exclusions": [
    [
      "S",
      "F"
    ],
    [
      "N",
      "F"
    ],
    [
      "Q",
      "K"
    ],
    [
      "C",
      "O"
    ],
    [
      "S",
      "P"
    ],
    [
      "D",
      "B"
    ],
    [
      "H",
      "A"
    ],
    [
      "I",
      "A"
    ],
    [
      "Q",
      "B"
    ],
    [
      "O",
      "K"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 12,
      "volume": 5,
      "weight": 12
    },
    {
      "name": "B",
      "value": 15,
      "volume": 3,
      "weight": 4
    },
    {
      "name": "C",
      "value": 36,
      "volume": 13,
      "weight": 5
    },
    {
      "name": "D",
      "value": 32,
      "volume": 8,
      "weight": 15
    },
    {
      "name": "E",
      "value": 41,
      "volume": 4,
      "weight": 4
    },
    {
      "name": "F",
      "value": 28,
      "volume": 6,
      "weight": 9
    },
    {
      "name": "G",
      "value": 52,
      "volume": 4,
      "weight": 8
    },
    {
      "name": "H",
      "value": 12,
      "volume": 14,
      "weight": 16
    },
    {
      "name": "I",
      "value": 52,
      "volume": 14,
      "weight": 7
    },
    {
      "name": "J",
      "value": 14,
      "volume": 10,
      "weight": 16
    },
    {
      "name": "K",
      "value": 29,
      "volume": 8,
      "weight": 15
    },
    {
      "name": "L",
      "value": 34,
      "volume": 5,
      "weight": 16
    },
    {
      "name": "M",
      "value": 38,
      "volume": 5,
      "weight": 13
    },
    {
      "name": "N",
      "value": 53,
      "volume": 10,
      "weight": 6
    },
    {
      "name": "O",
      "value": 11,
      "volume": 11,
      "weight": 4
    },
    {
      "name": "P",
      "value": 53,
      "volume": 3,
      "weight": 2
    },
    {
      "name": "Q",
      "value": 19,
      "volume": 5,
      "weight": 14
    },
    {
      "name": "R",
      "value": 40,
      "volume": 2,
      "weight": 2
    },
    {
      "name": "S",
      "value": 49,
      "volume": 5,
      "weight": 15
    }
  ]
}
```
-->
value=363;items=E,G,I,L,M,N,P,R

## case_2
Process this input:
```json
{
  "capacity": {
    "volume": 55,
    "weight": 63
  },
  "dependencies": {
    "K": "A",
    "M": "F",
    "O": "A",
    "Q": "E",
    "S": "P"
  },
  "exclusions": [
    [
      "D",
      "P"
    ],
    [
      "K",
      "B"
    ],
    [
      "E",
      "N"
    ],
    [
      "R",
      "G"
    ],
    [
      "B",
      "K"
    ],
    [
      "C",
      "E"
    ],
    [
      "M",
      "J"
    ],
    [
      "L",
      "P"
    ],
    [
      "Q",
      "D"
    ],
    [
      "M",
      "C"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 41,
      "volume": 9,
      "weight": 13
    },
    {
      "name": "B",
      "value": 52,
      "volume": 14,
      "weight": 14
    },
    {
      "name": "C",
      "value": 44,
      "volume": 3,
      "weight": 15
    },
    {
      "name": "D",
      "value": 29,
      "volume": 4,
      "weight": 3
    },
    {
      "name": "E",
      "value": 19,
      "volume": 11,
      "weight": 9
    },
    {
      "name": "F",
      "value": 33,
      "volume": 7,
      "weight": 2
    },
    {
      "name": "G",
      "value": 50,
      "volume": 2,
      "weight": 10
    },
    {
      "name": "H",
      "value": 44,
      "volume": 10,
      "weight": 15
    },
    {
      "name": "I",
      "value": 24,
      "volume": 6,
      "weight": 13
    },
    {
      "name": "J",
      "value": 53,
      "volume": 12,
      "weight": 15
    },
    {
      "name": "K",
      "value": 32,
      "volume": 11,
      "weight": 5
    },
    {
      "name": "L",
      "value": 47,
      "volume": 14,
      "weight": 11
    },
    {
      "name": "M",
      "value": 43,
      "volume": 4,
      "weight": 11
    },
    {
      "name": "N",
      "value": 23,
      "volume": 12,
      "weight": 14
    },
    {
      "name": "O",
      "value": 50,
      "volume": 2,
      "weight": 10
    },
    {
      "name": "P",
      "value": 25,
      "volume": 14,
      "weight": 9
    },
    {
      "name": "Q",
      "value": 51,
      "volume": 7,
      "weight": 10
    },
    {
      "name": "R",
      "value": 49,
      "volume": 13,
      "weight": 4
    },
    {
      "name": "S",
      "value": 19,
      "volume": 5,
      "weight": 5
    }
  ]
}
```
-->
value=302;items=A,B,D,F,G,L,O

## case_3
Process this input:
```json
{
  "capacity": {
    "volume": 56,
    "weight": 65
  },
  "dependencies": {
    "K": "C",
    "M": "E",
    "O": "H",
    "Q": "P",
    "S": "M"
  },
  "exclusions": [
    [
      "M",
      "K"
    ],
    [
      "D",
      "C"
    ],
    [
      "Q",
      "J"
    ],
    [
      "B",
      "H"
    ],
    [
      "A",
      "Q"
    ],
    [
      "O",
      "L"
    ],
    [
      "E",
      "C"
    ],
    [
      "J",
      "M"
    ],
    [
      "L",
      "D"
    ],
    [
      "L",
      "I"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 40,
      "volume": 9,
      "weight": 6
    },
    {
      "name": "B",
      "value": 50,
      "volume": 6,
      "weight": 5
    },
    {
      "name": "C",
      "value": 45,
      "volume": 11,
      "weight": 13
    },
    {
      "name": "D",
      "value": 48,
      "volume": 3,
      "weight": 3
    },
    {
      "name": "E",
      "value": 38,
      "volume": 3,
      "weight": 2
    },
    {
      "name": "F",
      "value": 15,
      "volume": 14,
      "weight": 2
    },
    {
      "name": "G",
      "value": 10,
      "volume": 5,
      "weight": 4
    },
    {
      "name": "H",
      "value": 15,
      "volume": 10,
      "weight": 3
    },
    {
      "name": "I",
      "value": 12,
      "volume": 9,
      "weight": 11
    },
    {
      "name": "J",
      "value": 47,
      "volume": 4,
      "weight": 16
    },
    {
      "name": "K",
      "value": 24,
      "volume": 6,
      "weight": 8
    },
    {
      "name": "L",
      "value": 36,
      "volume": 3,
      "weight": 11
    },
    {
      "name": "M",
      "value": 10,
      "volume": 4,
      "weight": 14
    },
    {
      "name": "N",
      "value": 33,
      "volume": 10,
      "weight": 2
    },
    {
      "name": "O",
      "value": 26,
      "volume": 2,
      "weight": 8
    },
    {
      "name": "P",
      "value": 49,
      "volume": 4,
      "weight": 12
    },
    {
      "name": "Q",
      "value": 48,
      "volume": 13,
      "weight": 15
    },
    {
      "name": "R",
      "value": 10,
      "volume": 9,
      "weight": 4
    },
    {
      "name": "S",
      "value": 34,
      "volume": 5,
      "weight": 12
    }
  ]
}
```
-->
value=327;items=A,B,D,E,G,I,J,N,P
