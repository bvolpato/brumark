---
name: Expert Dependency Scheduler
description: Simulate deterministic multi-worker dependency scheduling
type: qa
weight: 15.0
---

# Problem

At time 0 and after completions, assign lexicographically earliest ready unstarted tasks to free workers until none remain. Task ready only when all dependencies completed. Tasks finishing same instant all complete before new assignments. Return makespan and completion order (same-time completions lexicographic) as `makespan=...;order=A,B,...`.

# Test Cases

## case_1
Process this input:
```json
{
  "tasks": [
    {
      "dependencies": [],
      "duration": 10,
      "name": "A"
    },
    {
      "dependencies": [
        "A"
      ],
      "duration": 7,
      "name": "B"
    },
    {
      "dependencies": [
        "A",
        "B"
      ],
      "duration": 8,
      "name": "C"
    },
    {
      "dependencies": [
        "A",
        "B",
        "C"
      ],
      "duration": 6,
      "name": "D"
    },
    {
      "dependencies": [],
      "duration": 3,
      "name": "E"
    },
    {
      "dependencies": [
        "A",
        "E"
      ],
      "duration": 9,
      "name": "F"
    },
    {
      "dependencies": [
        "C"
      ],
      "duration": 7,
      "name": "G"
    },
    {
      "dependencies": [
        "G"
      ],
      "duration": 6,
      "name": "H"
    },
    {
      "dependencies": [
        "A"
      ],
      "duration": 4,
      "name": "I"
    },
    {
      "dependencies": [],
      "duration": 12,
      "name": "J"
    },
    {
      "dependencies": [],
      "duration": 11,
      "name": "K"
    },
    {
      "dependencies": [
        "F",
        "K"
      ],
      "duration": 9,
      "name": "L"
    },
    {
      "dependencies": [],
      "duration": 5,
      "name": "M"
    },
    {
      "dependencies": [],
      "duration": 5,
      "name": "N"
    },
    {
      "dependencies": [
        "B",
        "F",
        "K"
      ],
      "duration": 9,
      "name": "O"
    }
  ],
  "workers": 3
}
```
-->
makespan=41;order=E,A,J,K,B,I,F,M,C,N,L,D,G,O,H

## case_2
Process this input:
```json
{
  "tasks": [
    {
      "dependencies": [],
      "duration": 6,
      "name": "A"
    },
    {
      "dependencies": [
        "A"
      ],
      "duration": 8,
      "name": "B"
    },
    {
      "dependencies": [
        "A",
        "B"
      ],
      "duration": 12,
      "name": "C"
    },
    {
      "dependencies": [],
      "duration": 11,
      "name": "D"
    },
    {
      "dependencies": [],
      "duration": 11,
      "name": "E"
    },
    {
      "dependencies": [
        "A",
        "B",
        "D"
      ],
      "duration": 12,
      "name": "F"
    },
    {
      "dependencies": [],
      "duration": 2,
      "name": "G"
    },
    {
      "dependencies": [],
      "duration": 11,
      "name": "H"
    },
    {
      "dependencies": [
        "B",
        "D"
      ],
      "duration": 6,
      "name": "I"
    },
    {
      "dependencies": [
        "A",
        "D",
        "I"
      ],
      "duration": 13,
      "name": "J"
    },
    {
      "dependencies": [
        "H",
        "I"
      ],
      "duration": 3,
      "name": "K"
    },
    {
      "dependencies": [
        "B",
        "K"
      ],
      "duration": 9,
      "name": "L"
    },
    {
      "dependencies": [
        "C",
        "F",
        "I"
      ],
      "duration": 9,
      "name": "M"
    },
    {
      "dependencies": [
        "E",
        "I",
        "L"
      ],
      "duration": 9,
      "name": "N"
    },
    {
      "dependencies": [
        "I",
        "J"
      ],
      "duration": 11,
      "name": "O"
    }
  ],
  "workers": 3
}
```
-->
makespan=52;order=A,D,E,G,B,H,C,F,I,K,M,L,J,N,O

## case_3
Process this input:
```json
{
  "tasks": [
    {
      "dependencies": [],
      "duration": 9,
      "name": "A"
    },
    {
      "dependencies": [
        "A"
      ],
      "duration": 10,
      "name": "B"
    },
    {
      "dependencies": [
        "A",
        "B"
      ],
      "duration": 5,
      "name": "C"
    },
    {
      "dependencies": [
        "A",
        "B",
        "C"
      ],
      "duration": 3,
      "name": "D"
    },
    {
      "dependencies": [
        "A",
        "C"
      ],
      "duration": 11,
      "name": "E"
    },
    {
      "dependencies": [
        "A",
        "D",
        "E"
      ],
      "duration": 2,
      "name": "F"
    },
    {
      "dependencies": [
        "D",
        "E"
      ],
      "duration": 11,
      "name": "G"
    },
    {
      "dependencies": [],
      "duration": 2,
      "name": "H"
    },
    {
      "dependencies": [],
      "duration": 10,
      "name": "I"
    },
    {
      "dependencies": [
        "E",
        "I"
      ],
      "duration": 3,
      "name": "J"
    },
    {
      "dependencies": [
        "D"
      ],
      "duration": 2,
      "name": "K"
    },
    {
      "dependencies": [],
      "duration": 7,
      "name": "L"
    },
    {
      "dependencies": [],
      "duration": 4,
      "name": "M"
    },
    {
      "dependencies": [],
      "duration": 8,
      "name": "N"
    },
    {
      "dependencies": [
        "N"
      ],
      "duration": 13,
      "name": "O"
    }
  ],
  "workers": 3
}
```
-->
makespan=46;order=H,A,L,I,M,N,B,C,D,K,O,E,F,J,G

## case_4
Process this input:
```json
{
  "tasks": [
    {
      "dependencies": [],
      "duration": 5,
      "name": "A"
    },
    {
      "dependencies": [
        "A"
      ],
      "duration": 3,
      "name": "B"
    },
    {
      "dependencies": [],
      "duration": 8,
      "name": "C"
    },
    {
      "dependencies": [
        "A",
        "B"
      ],
      "duration": 8,
      "name": "D"
    },
    {
      "dependencies": [
        "B",
        "C"
      ],
      "duration": 4,
      "name": "E"
    },
    {
      "dependencies": [
        "D"
      ],
      "duration": 6,
      "name": "F"
    },
    {
      "dependencies": [
        "B"
      ],
      "duration": 3,
      "name": "G"
    },
    {
      "dependencies": [
        "A",
        "D"
      ],
      "duration": 5,
      "name": "H"
    },
    {
      "dependencies": [
        "D",
        "E",
        "F"
      ],
      "duration": 4,
      "name": "I"
    },
    {
      "dependencies": [],
      "duration": 6,
      "name": "J"
    },
    {
      "dependencies": [
        "C"
      ],
      "duration": 4,
      "name": "K"
    },
    {
      "dependencies": [
        "B",
        "C",
        "I"
      ],
      "duration": 4,
      "name": "L"
    },
    {
      "dependencies": [
        "A",
        "K"
      ],
      "duration": 8,
      "name": "M"
    },
    {
      "dependencies": [],
      "duration": 13,
      "name": "N"
    },
    {
      "dependencies": [
        "B",
        "L"
      ],
      "duration": 3,
      "name": "O"
    }
  ],
  "workers": 3
}
```
-->
makespan=33;order=A,J,B,C,E,G,D,K,N,F,H,I,M,L,O
