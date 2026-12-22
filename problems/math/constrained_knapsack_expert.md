---
name: Expert Constrained Knapsack
description: Optimize two-capacity selections with dependencies and exclusions
type: qa
weight: 15.0
---

# Problem

Choose subset of items maximizing total value while weight and volume stay within capacities. Exclusion pairs cannot both be selected. If item appears as dependency-map key, selecting it requires mapped item. On value tie choose lexicographically smallest sorted item-name tuple. Return `value=...;items=A,B,...`.

# Test Cases

## case_1
Process this input:
```json
{
  "capacity": {
    "volume": 35,
    "weight": 39
  },
  "dependencies": {
    "H": "B",
    "K": "J",
    "N": "J"
  },
  "exclusions": [
    [
      "E",
      "F"
    ],
    [
      "F",
      "D"
    ],
    [
      "G",
      "O"
    ],
    [
      "K",
      "I"
    ],
    [
      "G",
      "L"
    ],
    [
      "M",
      "H"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 12,
      "volume": 6,
      "weight": 9
    },
    {
      "name": "B",
      "value": 21,
      "volume": 7,
      "weight": 8
    },
    {
      "name": "C",
      "value": 23,
      "volume": 4,
      "weight": 6
    },
    {
      "name": "D",
      "value": 35,
      "volume": 10,
      "weight": 10
    },
    {
      "name": "E",
      "value": 11,
      "volume": 9,
      "weight": 11
    },
    {
      "name": "F",
      "value": 28,
      "volume": 9,
      "weight": 10
    },
    {
      "name": "G",
      "value": 20,
      "volume": 7,
      "weight": 3
    },
    {
      "name": "H",
      "value": 30,
      "volume": 8,
      "weight": 3
    },
    {
      "name": "I",
      "value": 23,
      "volume": 3,
      "weight": 5
    },
    {
      "name": "J",
      "value": 27,
      "volume": 2,
      "weight": 2
    },
    {
      "name": "K",
      "value": 14,
      "volume": 4,
      "weight": 3
    },
    {
      "name": "L",
      "value": 33,
      "volume": 7,
      "weight": 8
    },
    {
      "name": "M",
      "value": 31,
      "volume": 3,
      "weight": 9
    },
    {
      "name": "N",
      "value": 29,
      "volume": 6,
      "weight": 4
    },
    {
      "name": "O",
      "value": 9,
      "volume": 8,
      "weight": 9
    },
    {
      "name": "P",
      "value": 16,
      "volume": 11,
      "weight": 4
    }
  ]
}
```
-->
value=188;items=C,D,G,I,J,M,N

## case_2
Process this input:
```json
{
  "capacity": {
    "volume": 36,
    "weight": 41
  },
  "dependencies": {
    "H": "G",
    "K": "B",
    "N": "J"
  },
  "exclusions": [
    [
      "E",
      "L"
    ],
    [
      "L",
      "A"
    ],
    [
      "N",
      "O"
    ],
    [
      "L",
      "P"
    ],
    [
      "I",
      "D"
    ],
    [
      "P",
      "O"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 24,
      "volume": 2,
      "weight": 3
    },
    {
      "name": "B",
      "value": 31,
      "volume": 10,
      "weight": 12
    },
    {
      "name": "C",
      "value": 21,
      "volume": 2,
      "weight": 7
    },
    {
      "name": "D",
      "value": 28,
      "volume": 2,
      "weight": 13
    },
    {
      "name": "E",
      "value": 15,
      "volume": 8,
      "weight": 8
    },
    {
      "name": "F",
      "value": 28,
      "volume": 7,
      "weight": 8
    },
    {
      "name": "G",
      "value": 9,
      "volume": 7,
      "weight": 13
    },
    {
      "name": "H",
      "value": 11,
      "volume": 5,
      "weight": 6
    },
    {
      "name": "I",
      "value": 14,
      "volume": 11,
      "weight": 3
    },
    {
      "name": "J",
      "value": 21,
      "volume": 7,
      "weight": 3
    },
    {
      "name": "K",
      "value": 24,
      "volume": 9,
      "weight": 10
    },
    {
      "name": "L",
      "value": 39,
      "volume": 5,
      "weight": 4
    },
    {
      "name": "M",
      "value": 26,
      "volume": 11,
      "weight": 7
    },
    {
      "name": "N",
      "value": 9,
      "volume": 5,
      "weight": 7
    },
    {
      "name": "O",
      "value": 18,
      "volume": 6,
      "weight": 2
    },
    {
      "name": "P",
      "value": 22,
      "volume": 7,
      "weight": 11
    }
  ]
}
```
-->
value=160;items=C,D,F,L,M,O

## case_3
Process this input:
```json
{
  "capacity": {
    "volume": 37,
    "weight": 43
  },
  "dependencies": {
    "H": "B",
    "K": "A",
    "N": "D"
  },
  "exclusions": [
    [
      "K",
      "D"
    ],
    [
      "E",
      "H"
    ],
    [
      "G",
      "N"
    ],
    [
      "E",
      "J"
    ],
    [
      "G",
      "L"
    ],
    [
      "J",
      "C"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 11,
      "volume": 10,
      "weight": 3
    },
    {
      "name": "B",
      "value": 38,
      "volume": 2,
      "weight": 9
    },
    {
      "name": "C",
      "value": 8,
      "volume": 5,
      "weight": 6
    },
    {
      "name": "D",
      "value": 21,
      "volume": 6,
      "weight": 6
    },
    {
      "name": "E",
      "value": 8,
      "volume": 8,
      "weight": 8
    },
    {
      "name": "F",
      "value": 38,
      "volume": 10,
      "weight": 4
    },
    {
      "name": "G",
      "value": 10,
      "volume": 10,
      "weight": 8
    },
    {
      "name": "H",
      "value": 37,
      "volume": 9,
      "weight": 13
    },
    {
      "name": "I",
      "value": 17,
      "volume": 9,
      "weight": 6
    },
    {
      "name": "J",
      "value": 37,
      "volume": 4,
      "weight": 12
    },
    {
      "name": "K",
      "value": 32,
      "volume": 11,
      "weight": 5
    },
    {
      "name": "L",
      "value": 25,
      "volume": 9,
      "weight": 2
    },
    {
      "name": "M",
      "value": 29,
      "volume": 5,
      "weight": 3
    },
    {
      "name": "N",
      "value": 30,
      "volume": 11,
      "weight": 12
    },
    {
      "name": "O",
      "value": 24,
      "volume": 6,
      "weight": 8
    },
    {
      "name": "P",
      "value": 14,
      "volume": 6,
      "weight": 3
    }
  ]
}
```
-->
value=191;items=B,F,J,L,M,O

## case_4
Process this input:
```json
{
  "capacity": {
    "volume": 38,
    "weight": 45
  },
  "dependencies": {
    "H": "A",
    "K": "D",
    "N": "E"
  },
  "exclusions": [
    [
      "C",
      "A"
    ],
    [
      "A",
      "B"
    ],
    [
      "M",
      "C"
    ],
    [
      "I",
      "G"
    ],
    [
      "D",
      "H"
    ],
    [
      "J",
      "M"
    ]
  ],
  "items": [
    {
      "name": "A",
      "value": 8,
      "volume": 4,
      "weight": 6
    },
    {
      "name": "B",
      "value": 27,
      "volume": 4,
      "weight": 6
    },
    {
      "name": "C",
      "value": 18,
      "volume": 5,
      "weight": 10
    },
    {
      "name": "D",
      "value": 30,
      "volume": 11,
      "weight": 8
    },
    {
      "name": "E",
      "value": 18,
      "volume": 4,
      "weight": 12
    },
    {
      "name": "F",
      "value": 10,
      "volume": 10,
      "weight": 5
    },
    {
      "name": "G",
      "value": 12,
      "volume": 9,
      "weight": 11
    },
    {
      "name": "H",
      "value": 25,
      "volume": 2,
      "weight": 11
    },
    {
      "name": "I",
      "value": 39,
      "volume": 5,
      "weight": 13
    },
    {
      "name": "J",
      "value": 30,
      "volume": 2,
      "weight": 3
    },
    {
      "name": "K",
      "value": 19,
      "volume": 8,
      "weight": 5
    },
    {
      "name": "L",
      "value": 28,
      "volume": 11,
      "weight": 13
    },
    {
      "name": "M",
      "value": 29,
      "volume": 11,
      "weight": 7
    },
    {
      "name": "N",
      "value": 28,
      "volume": 9,
      "weight": 3
    },
    {
      "name": "O",
      "value": 27,
      "volume": 8,
      "weight": 8
    },
    {
      "name": "P",
      "value": 35,
      "volume": 2,
      "weight": 13
    }
  ]
}
```
-->
value=172;items=B,D,E,I,J,N
