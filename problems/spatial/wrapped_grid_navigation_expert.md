---
name: Expert Wrapped Grid Navigation
description: Track wrapped movement with blocking and visit counts
type: qa
weight: 15.0
---

# Problem

Track robot on wrapping grid. `x` increases eastward. Either common y-axis convention is accepted: north may decrement `y` (screen coordinates) or increment `y` (Cartesian coordinates), provided cardinal movement remains consistent. `turn` rotates left or right. For `move`, advance one step at time in current direction; if next wrapped cell is blocked, stop remaining steps for that command. Count distinct visited cells including start. Return `x=...;y=...;dir=...;visited=...`.

# Test Cases

## case_1
Process this input:
```json
{
  "blocked": [
    [
      1,
      4
    ],
    [
      3,
      0
    ],
    [
      3,
      6
    ],
    [
      4,
      7
    ],
    [
      5,
      3
    ],
    [
      5,
      7
    ],
    [
      5,
      8
    ],
    [
      6,
      3
    ],
    [
      6,
      8
    ],
    [
      7,
      1
    ],
    [
      7,
      2
    ],
    [
      8,
      2
    ]
  ],
  "commands": [
    {
      "turn": "L"
    },
    {
      "move": 1
    },
    {
      "move": 3
    },
    {
      "turn": "L"
    },
    {
      "move": 8
    },
    {
      "move": 7
    },
    {
      "turn": "L"
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "move": 9
    },
    {
      "move": 6
    },
    {
      "move": 1
    },
    {
      "turn": "R"
    },
    {
      "move": 4
    },
    {
      "move": 2
    },
    {
      "move": 5
    },
    {
      "turn": "L"
    },
    {
      "move": 4
    },
    {
      "move": 4
    },
    {
      "move": 7
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "move": 4
    },
    {
      "move": 8
    },
    {
      "move": 4
    },
    {
      "move": 4
    },
    {
      "move": 1
    }
  ],
  "height": 9,
  "start": {
    "direction": "N",
    "x": 6,
    "y": 0
  },
  "width": 9
}
```
-->
x=7;y=0;dir=S;visited=17 | x=4;y=8;dir=S;visited=11

## case_2
Process this input:
```json
{
  "blocked": [
    [
      0,
      2
    ],
    [
      0,
      4
    ],
    [
      3,
      2
    ],
    [
      4,
      1
    ],
    [
      4,
      7
    ],
    [
      5,
      3
    ],
    [
      5,
      6
    ],
    [
      5,
      7
    ],
    [
      6,
      1
    ],
    [
      7,
      0
    ],
    [
      7,
      2
    ],
    [
      8,
      5
    ],
    [
      8,
      6
    ]
  ],
  "commands": [
    {
      "turn": "R"
    },
    {
      "move": 7
    },
    {
      "move": 5
    },
    {
      "turn": "R"
    },
    {
      "move": 1
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "move": 5
    },
    {
      "move": 3
    },
    {
      "turn": "R"
    },
    {
      "turn": "L"
    },
    {
      "turn": "L"
    },
    {
      "move": 4
    },
    {
      "turn": "L"
    },
    {
      "move": 8
    },
    {
      "move": 9
    },
    {
      "move": 4
    },
    {
      "move": 7
    },
    {
      "move": 7
    },
    {
      "move": 2
    },
    {
      "move": 6
    },
    {
      "move": 2
    },
    {
      "turn": "L"
    },
    {
      "turn": "L"
    },
    {
      "turn": "L"
    },
    {
      "move": 9
    },
    {
      "turn": "L"
    },
    {
      "move": 7
    },
    {
      "move": 2
    },
    {
      "turn": "L"
    },
    {
      "move": 5
    }
  ],
  "height": 9,
  "start": {
    "direction": "E",
    "x": 3,
    "y": 7
  },
  "width": 9
}
```
-->
x=0;y=1;dir=S;visited=14 | x=7;y=1;dir=S;visited=19

## case_3
Process this input:
```json
{
  "blocked": [
    [
      0,
      2
    ],
    [
      2,
      3
    ],
    [
      2,
      4
    ],
    [
      2,
      6
    ],
    [
      3,
      4
    ],
    [
      3,
      5
    ],
    [
      4,
      1
    ],
    [
      6,
      4
    ],
    [
      6,
      7
    ],
    [
      7,
      0
    ],
    [
      8,
      0
    ],
    [
      8,
      3
    ]
  ],
  "commands": [
    {
      "move": 5
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "move": 9
    },
    {
      "turn": "L"
    },
    {
      "move": 3
    },
    {
      "turn": "L"
    },
    {
      "move": 4
    },
    {
      "move": 2
    },
    {
      "turn": "R"
    },
    {
      "move": 2
    },
    {
      "move": 3
    },
    {
      "turn": "R"
    },
    {
      "turn": "L"
    },
    {
      "move": 4
    },
    {
      "move": 3
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "turn": "L"
    },
    {
      "move": 9
    },
    {
      "turn": "L"
    },
    {
      "move": 7
    },
    {
      "turn": "L"
    },
    {
      "turn": "L"
    },
    {
      "turn": "R"
    },
    {
      "turn": "L"
    },
    {
      "move": 3
    },
    {
      "turn": "L"
    },
    {
      "move": 3
    },
    {
      "move": 4
    },
    {
      "move": 2
    },
    {
      "turn": "L"
    },
    {
      "move": 4
    },
    {
      "move": 8
    }
  ],
  "height": 9,
  "start": {
    "direction": "N",
    "x": 7,
    "y": 3
  },
  "width": 9
}
```
-->
x=8;y=2;dir=E;visited=31 | x=5;y=7;dir=E;visited=29

## case_4
Process this input:
```json
{
  "blocked": [
    [
      0,
      2
    ],
    [
      0,
      3
    ],
    [
      0,
      4
    ],
    [
      1,
      0
    ],
    [
      2,
      1
    ],
    [
      2,
      7
    ],
    [
      3,
      7
    ],
    [
      5,
      3
    ],
    [
      5,
      8
    ],
    [
      6,
      5
    ],
    [
      7,
      2
    ],
    [
      8,
      2
    ],
    [
      8,
      4
    ],
    [
      8,
      7
    ]
  ],
  "commands": [
    {
      "turn": "L"
    },
    {
      "move": 3
    },
    {
      "move": 4
    },
    {
      "turn": "R"
    },
    {
      "move": 9
    },
    {
      "move": 2
    },
    {
      "move": 1
    },
    {
      "move": 2
    },
    {
      "move": 5
    },
    {
      "move": 9
    },
    {
      "turn": "L"
    },
    {
      "turn": "R"
    },
    {
      "move": 8
    },
    {
      "move": 1
    },
    {
      "turn": "R"
    },
    {
      "move": 2
    },
    {
      "move": 9
    },
    {
      "move": 9
    },
    {
      "move": 2
    },
    {
      "move": 1
    },
    {
      "move": 6
    },
    {
      "move": 3
    },
    {
      "turn": "R"
    },
    {
      "move": 6
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "move": 4
    },
    {
      "move": 9
    },
    {
      "move": 9
    },
    {
      "turn": "R"
    },
    {
      "move": 3
    },
    {
      "move": 3
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "turn": "R"
    },
    {
      "move": 7
    },
    {
      "move": 6
    }
  ],
  "height": 9,
  "start": {
    "direction": "W",
    "x": 2,
    "y": 6
  },
  "width": 9
}
```
-->
x=6;y=8;dir=W;visited=29 | x=1;y=4;dir=W;visited=27
