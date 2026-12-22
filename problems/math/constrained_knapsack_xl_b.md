---
name: Expert XL Constrained Knapsack B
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
    "volume": 52,
    "weight": 58
  },
  "dependencies": {
    "K": "J",
    "M": "J",
    "O": "H",
    "Q": "K",
    "S": "I"
  },
  "exclusions": [
    [
      "O",
      "L"
    ],
    [
      "K",
      "I"
    ],
    [
      "H",
      "B"
    ],
    [
      "N",
      "Q"
    ],
    [
      "D",
      "G"
    ],
    [
      "N",
      "D"
    ],
    [
      "Q",
      "R"
    ],
    [
      "I",
      "Q"
    ],
    [
      "S",
      "B"
    ],
    [
      "C",
      "M"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 37,
      "volume": 9,
      "weight": 2
    },
    {
      "name": "B",
      "value": 12,
      "volume": 11,
      "weight": 14
    },
    {
      "name": "C",
      "value": 51,
      "volume": 5,
      "weight": 3
    },
    {
      "name": "D",
      "value": 17,
      "volume": 9,
      "weight": 14
    },
    {
      "name": "E",
      "value": 15,
      "volume": 14,
      "weight": 10
    },
    {
      "name": "F",
      "value": 49,
      "volume": 4,
      "weight": 14
    },
    {
      "name": "G",
      "value": 30,
      "volume": 12,
      "weight": 10
    },
    {
      "name": "H",
      "value": 28,
      "volume": 3,
      "weight": 3
    },
    {
      "name": "I",
      "value": 40,
      "volume": 7,
      "weight": 11
    },
    {
      "name": "J",
      "value": 36,
      "volume": 2,
      "weight": 5
    },
    {
      "name": "K",
      "value": 43,
      "volume": 2,
      "weight": 4
    },
    {
      "name": "L",
      "value": 51,
      "volume": 8,
      "weight": 5
    },
    {
      "name": "M",
      "value": 36,
      "volume": 5,
      "weight": 4
    },
    {
      "name": "N",
      "value": 32,
      "volume": 5,
      "weight": 14
    },
    {
      "name": "O",
      "value": 30,
      "volume": 14,
      "weight": 11
    },
    {
      "name": "P",
      "value": 32,
      "volume": 9,
      "weight": 2
    },
    {
      "name": "Q",
      "value": 17,
      "volume": 6,
      "weight": 7
    },
    {
      "name": "R",
      "value": 22,
      "volume": 13,
      "weight": 6
    },
    {
      "name": "S",
      "value": 44,
      "volume": 11,
      "weight": 6
    }
  ]
}
```
-->
value=359;items=A,C,F,H,J,K,L,N,P

## case_2
Process this input:
```json
{
  "capacity": {
    "volume": 53,
    "weight": 60
  },
  "dependencies": {
    "K": "D",
    "M": "D",
    "O": "C",
    "Q": "L",
    "S": "P"
  },
  "exclusions": [
    [
      "A",
      "N"
    ],
    [
      "O",
      "Q"
    ],
    [
      "M",
      "A"
    ],
    [
      "G",
      "H"
    ],
    [
      "F",
      "N"
    ],
    [
      "A",
      "J"
    ],
    [
      "N",
      "D"
    ],
    [
      "E",
      "M"
    ],
    [
      "L",
      "D"
    ],
    [
      "Q",
      "C"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 43,
      "volume": 14,
      "weight": 8
    },
    {
      "name": "B",
      "value": 27,
      "volume": 6,
      "weight": 14
    },
    {
      "name": "C",
      "value": 15,
      "volume": 4,
      "weight": 3
    },
    {
      "name": "D",
      "value": 37,
      "volume": 13,
      "weight": 16
    },
    {
      "name": "E",
      "value": 32,
      "volume": 9,
      "weight": 11
    },
    {
      "name": "F",
      "value": 10,
      "volume": 6,
      "weight": 7
    },
    {
      "name": "G",
      "value": 32,
      "volume": 7,
      "weight": 2
    },
    {
      "name": "H",
      "value": 16,
      "volume": 11,
      "weight": 11
    },
    {
      "name": "I",
      "value": 31,
      "volume": 10,
      "weight": 10
    },
    {
      "name": "J",
      "value": 35,
      "volume": 6,
      "weight": 2
    },
    {
      "name": "K",
      "value": 15,
      "volume": 13,
      "weight": 7
    },
    {
      "name": "L",
      "value": 44,
      "volume": 6,
      "weight": 16
    },
    {
      "name": "M",
      "value": 32,
      "volume": 4,
      "weight": 3
    },
    {
      "name": "N",
      "value": 43,
      "volume": 3,
      "weight": 15
    },
    {
      "name": "O",
      "value": 44,
      "volume": 4,
      "weight": 16
    },
    {
      "name": "P",
      "value": 39,
      "volume": 12,
      "weight": 2
    },
    {
      "name": "Q",
      "value": 37,
      "volume": 7,
      "weight": 14
    },
    {
      "name": "R",
      "value": 41,
      "volume": 3,
      "weight": 16
    },
    {
      "name": "S",
      "value": 21,
      "volume": 14,
      "weight": 6
    }
  ]
}
```
-->
value=275;items=C,D,G,J,M,O,P,R

## case_3
Process this input:
```json
{
  "capacity": {
    "volume": 54,
    "weight": 62
  },
  "dependencies": {
    "K": "I",
    "M": "H",
    "O": "J",
    "Q": "C",
    "S": "E"
  },
  "exclusions": [
    [
      "I",
      "B"
    ],
    [
      "K",
      "L"
    ],
    [
      "L",
      "P"
    ],
    [
      "F",
      "L"
    ],
    [
      "L",
      "S"
    ],
    [
      "F",
      "C"
    ],
    [
      "G",
      "R"
    ],
    [
      "F",
      "G"
    ],
    [
      "K",
      "D"
    ],
    [
      "S",
      "O"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 36,
      "volume": 6,
      "weight": 10
    },
    {
      "name": "B",
      "value": 42,
      "volume": 12,
      "weight": 9
    },
    {
      "name": "C",
      "value": 50,
      "volume": 14,
      "weight": 8
    },
    {
      "name": "D",
      "value": 24,
      "volume": 14,
      "weight": 4
    },
    {
      "name": "E",
      "value": 19,
      "volume": 10,
      "weight": 7
    },
    {
      "name": "F",
      "value": 48,
      "volume": 10,
      "weight": 15
    },
    {
      "name": "G",
      "value": 36,
      "volume": 13,
      "weight": 9
    },
    {
      "name": "H",
      "value": 48,
      "volume": 3,
      "weight": 2
    },
    {
      "name": "I",
      "value": 15,
      "volume": 7,
      "weight": 8
    },
    {
      "name": "J",
      "value": 37,
      "volume": 12,
      "weight": 14
    },
    {
      "name": "K",
      "value": 32,
      "volume": 8,
      "weight": 4
    },
    {
      "name": "L",
      "value": 39,
      "volume": 10,
      "weight": 10
    },
    {
      "name": "M",
      "value": 9,
      "volume": 13,
      "weight": 14
    },
    {
      "name": "N",
      "value": 39,
      "volume": 14,
      "weight": 5
    },
    {
      "name": "O",
      "value": 52,
      "volume": 10,
      "weight": 5
    },
    {
      "name": "P",
      "value": 15,
      "volume": 7,
      "weight": 7
    },
    {
      "name": "Q",
      "value": 19,
      "volume": 9,
      "weight": 9
    },
    {
      "name": "R",
      "value": 19,
      "volume": 4,
      "weight": 10
    },
    {
      "name": "S",
      "value": 15,
      "volume": 4,
      "weight": 11
    }
  ]
}
```
-->
value=263;items=A,B,F,H,J,O
