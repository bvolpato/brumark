---
name: Expert XL Constrained Knapsack A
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
    "volume": 50,
    "weight": 55
  },
  "dependencies": {
    "K": "A",
    "M": "H",
    "O": "B",
    "Q": "H",
    "S": "G"
  },
  "exclusions": [
    [
      "K",
      "I"
    ],
    [
      "G",
      "L"
    ],
    [
      "K",
      "O"
    ],
    [
      "K",
      "C"
    ],
    [
      "F",
      "S"
    ],
    [
      "A",
      "P"
    ],
    [
      "C",
      "F"
    ],
    [
      "N",
      "E"
    ],
    [
      "P",
      "E"
    ],
    [
      "D",
      "E"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 35,
      "volume": 10,
      "weight": 9
    },
    {
      "name": "B",
      "value": 15,
      "volume": 14,
      "weight": 5
    },
    {
      "name": "C",
      "value": 38,
      "volume": 14,
      "weight": 3
    },
    {
      "name": "D",
      "value": 27,
      "volume": 10,
      "weight": 13
    },
    {
      "name": "E",
      "value": 30,
      "volume": 2,
      "weight": 13
    },
    {
      "name": "F",
      "value": 28,
      "volume": 3,
      "weight": 14
    },
    {
      "name": "G",
      "value": 34,
      "volume": 5,
      "weight": 7
    },
    {
      "name": "H",
      "value": 45,
      "volume": 14,
      "weight": 2
    },
    {
      "name": "I",
      "value": 16,
      "volume": 7,
      "weight": 2
    },
    {
      "name": "J",
      "value": 28,
      "volume": 6,
      "weight": 14
    },
    {
      "name": "K",
      "value": 53,
      "volume": 2,
      "weight": 10
    },
    {
      "name": "L",
      "value": 45,
      "volume": 8,
      "weight": 14
    },
    {
      "name": "M",
      "value": 19,
      "volume": 8,
      "weight": 9
    },
    {
      "name": "N",
      "value": 29,
      "volume": 9,
      "weight": 11
    },
    {
      "name": "O",
      "value": 22,
      "volume": 2,
      "weight": 9
    },
    {
      "name": "P",
      "value": 25,
      "volume": 3,
      "weight": 9
    },
    {
      "name": "Q",
      "value": 38,
      "volume": 2,
      "weight": 2
    },
    {
      "name": "R",
      "value": 9,
      "volume": 6,
      "weight": 16
    },
    {
      "name": "S",
      "value": 40,
      "volume": 12,
      "weight": 12
    }
  ]
}
```
-->
value=275;items=A,E,G,H,K,Q,S

## case_2
Process this input:
```json
{
  "capacity": {
    "volume": 51,
    "weight": 57
  },
  "dependencies": {
    "K": "F",
    "M": "I",
    "O": "L",
    "Q": "P",
    "S": "L"
  },
  "exclusions": [
    [
      "I",
      "B"
    ],
    [
      "D",
      "L"
    ],
    [
      "K",
      "P"
    ],
    [
      "J",
      "R"
    ],
    [
      "K",
      "P"
    ],
    [
      "Q",
      "B"
    ],
    [
      "R",
      "P"
    ],
    [
      "E",
      "N"
    ],
    [
      "O",
      "B"
    ],
    [
      "R",
      "H"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 26,
      "volume": 7,
      "weight": 6
    },
    {
      "name": "B",
      "value": 34,
      "volume": 4,
      "weight": 3
    },
    {
      "name": "C",
      "value": 24,
      "volume": 5,
      "weight": 7
    },
    {
      "name": "D",
      "value": 9,
      "volume": 9,
      "weight": 11
    },
    {
      "name": "E",
      "value": 22,
      "volume": 4,
      "weight": 15
    },
    {
      "name": "F",
      "value": 20,
      "volume": 6,
      "weight": 7
    },
    {
      "name": "G",
      "value": 39,
      "volume": 14,
      "weight": 14
    },
    {
      "name": "H",
      "value": 37,
      "volume": 13,
      "weight": 13
    },
    {
      "name": "I",
      "value": 9,
      "volume": 4,
      "weight": 5
    },
    {
      "name": "J",
      "value": 9,
      "volume": 12,
      "weight": 12
    },
    {
      "name": "K",
      "value": 30,
      "volume": 4,
      "weight": 16
    },
    {
      "name": "L",
      "value": 9,
      "volume": 8,
      "weight": 2
    },
    {
      "name": "M",
      "value": 28,
      "volume": 13,
      "weight": 5
    },
    {
      "name": "N",
      "value": 10,
      "volume": 7,
      "weight": 6
    },
    {
      "name": "O",
      "value": 24,
      "volume": 14,
      "weight": 13
    },
    {
      "name": "P",
      "value": 11,
      "volume": 2,
      "weight": 2
    },
    {
      "name": "Q",
      "value": 30,
      "volume": 6,
      "weight": 7
    },
    {
      "name": "R",
      "value": 13,
      "volume": 8,
      "weight": 8
    },
    {
      "name": "S",
      "value": 39,
      "volume": 6,
      "weight": 7
    }
  ]
}
```
-->
value=204;items=A,B,C,E,G,L,P,S

## case_3
Process this input:
```json
{
  "capacity": {
    "volume": 52,
    "weight": 59
  },
  "dependencies": {
    "K": "G",
    "M": "I",
    "O": "A",
    "Q": "D",
    "S": "B"
  },
  "exclusions": [
    [
      "E",
      "J"
    ],
    [
      "B",
      "R"
    ],
    [
      "S",
      "G"
    ],
    [
      "F",
      "R"
    ],
    [
      "D",
      "N"
    ],
    [
      "F",
      "B"
    ],
    [
      "J",
      "O"
    ],
    [
      "I",
      "N"
    ],
    [
      "S",
      "N"
    ],
    [
      "M",
      "O"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 31,
      "volume": 5,
      "weight": 2
    },
    {
      "name": "B",
      "value": 50,
      "volume": 2,
      "weight": 11
    },
    {
      "name": "C",
      "value": 12,
      "volume": 11,
      "weight": 16
    },
    {
      "name": "D",
      "value": 44,
      "volume": 5,
      "weight": 16
    },
    {
      "name": "E",
      "value": 24,
      "volume": 14,
      "weight": 15
    },
    {
      "name": "F",
      "value": 12,
      "volume": 6,
      "weight": 10
    },
    {
      "name": "G",
      "value": 11,
      "volume": 13,
      "weight": 8
    },
    {
      "name": "H",
      "value": 12,
      "volume": 13,
      "weight": 9
    },
    {
      "name": "I",
      "value": 43,
      "volume": 12,
      "weight": 16
    },
    {
      "name": "J",
      "value": 25,
      "volume": 9,
      "weight": 7
    },
    {
      "name": "K",
      "value": 30,
      "volume": 13,
      "weight": 5
    },
    {
      "name": "L",
      "value": 26,
      "volume": 2,
      "weight": 10
    },
    {
      "name": "M",
      "value": 32,
      "volume": 2,
      "weight": 5
    },
    {
      "name": "N",
      "value": 23,
      "volume": 7,
      "weight": 5
    },
    {
      "name": "O",
      "value": 11,
      "volume": 13,
      "weight": 7
    },
    {
      "name": "P",
      "value": 9,
      "volume": 13,
      "weight": 14
    },
    {
      "name": "Q",
      "value": 10,
      "volume": 6,
      "weight": 9
    },
    {
      "name": "R",
      "value": 11,
      "volume": 13,
      "weight": 9
    },
    {
      "name": "S",
      "value": 34,
      "volume": 4,
      "weight": 13
    }
  ]
}
```
-->
value=225;items=A,B,D,I,J,M
