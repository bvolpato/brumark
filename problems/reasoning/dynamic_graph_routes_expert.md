---
name: Expert Dynamic Graph Routes
description: Track shortest paths through directed weighted graph mutations
type: qa
weight: 15.0
---

# Problem

Start with directed weighted edges. Process operations sequentially: `set` replaces or creates directed edge weight, `remove` removes directed edge if present, and `query` asks shortest directed-path distance using current graph. Return query answers comma-separated, using `unreachable` when needed.

# Test Cases

## case_1
Process this input:
```json
{
  "edges": [
    {
      "source": "A",
      "target": "B",
      "weight": 3
    },
    {
      "source": "A",
      "target": "C",
      "weight": 11
    },
    {
      "source": "A",
      "target": "D",
      "weight": 5
    },
    {
      "source": "A",
      "target": "E",
      "weight": 1
    },
    {
      "source": "A",
      "target": "H",
      "weight": 8
    },
    {
      "source": "B",
      "target": "A",
      "weight": 6
    },
    {
      "source": "B",
      "target": "C",
      "weight": 1
    },
    {
      "source": "B",
      "target": "E",
      "weight": 2
    },
    {
      "source": "C",
      "target": "B",
      "weight": 9
    },
    {
      "source": "C",
      "target": "D",
      "weight": 2
    },
    {
      "source": "D",
      "target": "C",
      "weight": 8
    },
    {
      "source": "D",
      "target": "E",
      "weight": 11
    },
    {
      "source": "E",
      "target": "D",
      "weight": 6
    },
    {
      "source": "E",
      "target": "F",
      "weight": 4
    },
    {
      "source": "F",
      "target": "A",
      "weight": 11
    },
    {
      "source": "F",
      "target": "E",
      "weight": 8
    },
    {
      "source": "F",
      "target": "G",
      "weight": 2
    },
    {
      "source": "G",
      "target": "A",
      "weight": 11
    },
    {
      "source": "G",
      "target": "F",
      "weight": 10
    },
    {
      "source": "G",
      "target": "H",
      "weight": 4
    },
    {
      "source": "H",
      "target": "A",
      "weight": 5
    },
    {
      "source": "H",
      "target": "B",
      "weight": 17
    },
    {
      "source": "H",
      "target": "C",
      "weight": 7
    },
    {
      "source": "H",
      "target": "G",
      "weight": 10
    }
  ],
  "nodes": [
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "G",
    "H"
  ],
  "operations": [
    {
      "op": "remove",
      "source": "C",
      "target": "B"
    },
    {
      "op": "set",
      "source": "E",
      "target": "G",
      "weight": 19
    },
    {
      "op": "query",
      "source": "E",
      "target": "G"
    },
    {
      "op": "set",
      "source": "G",
      "target": "F",
      "weight": 17
    },
    {
      "op": "remove",
      "source": "B",
      "target": "A"
    },
    {
      "op": "query",
      "source": "E",
      "target": "F"
    },
    {
      "op": "set",
      "source": "G",
      "target": "C",
      "weight": 7
    },
    {
      "op": "set",
      "source": "D",
      "target": "G",
      "weight": 2
    },
    {
      "op": "query",
      "source": "D",
      "target": "H"
    },
    {
      "op": "set",
      "source": "E",
      "target": "C",
      "weight": 19
    },
    {
      "op": "set",
      "source": "C",
      "target": "F",
      "weight": 10
    },
    {
      "op": "query",
      "source": "B",
      "target": "C"
    },
    {
      "op": "remove",
      "source": "B",
      "target": "C"
    },
    {
      "op": "set",
      "source": "B",
      "target": "C",
      "weight": 9
    }
  ]
}
```
-->
6,4,6,1

## case_2
Process this input:
```json
{
  "edges": [
    {
      "source": "A",
      "target": "B",
      "weight": 9
    },
    {
      "source": "A",
      "target": "H",
      "weight": 2
    },
    {
      "source": "B",
      "target": "A",
      "weight": 4
    },
    {
      "source": "B",
      "target": "C",
      "weight": 9
    },
    {
      "source": "B",
      "target": "D",
      "weight": 8
    },
    {
      "source": "C",
      "target": "B",
      "weight": 5
    },
    {
      "source": "C",
      "target": "D",
      "weight": 8
    },
    {
      "source": "C",
      "target": "G",
      "weight": 5
    },
    {
      "source": "D",
      "target": "C",
      "weight": 8
    },
    {
      "source": "D",
      "target": "E",
      "weight": 4
    },
    {
      "source": "D",
      "target": "F",
      "weight": 2
    },
    {
      "source": "E",
      "target": "C",
      "weight": 4
    },
    {
      "source": "E",
      "target": "D",
      "weight": 3
    },
    {
      "source": "E",
      "target": "F",
      "weight": 7
    },
    {
      "source": "F",
      "target": "A",
      "weight": 7
    },
    {
      "source": "F",
      "target": "D",
      "weight": 8
    },
    {
      "source": "F",
      "target": "E",
      "weight": 4
    },
    {
      "source": "F",
      "target": "G",
      "weight": 6
    },
    {
      "source": "F",
      "target": "H",
      "weight": 3
    },
    {
      "source": "G",
      "target": "A",
      "weight": 12
    },
    {
      "source": "G",
      "target": "F",
      "weight": 7
    },
    {
      "source": "G",
      "target": "H",
      "weight": 8
    },
    {
      "source": "H",
      "target": "A",
      "weight": 3
    },
    {
      "source": "H",
      "target": "G",
      "weight": 6
    }
  ],
  "nodes": [
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "G",
    "H"
  ],
  "operations": [
    {
      "op": "remove",
      "source": "G",
      "target": "H"
    },
    {
      "op": "set",
      "source": "C",
      "target": "D",
      "weight": 15
    },
    {
      "op": "query",
      "source": "C",
      "target": "B"
    },
    {
      "op": "set",
      "source": "D",
      "target": "B",
      "weight": 15
    },
    {
      "op": "remove",
      "source": "F",
      "target": "H"
    },
    {
      "op": "query",
      "source": "E",
      "target": "D"
    },
    {
      "op": "set",
      "source": "H",
      "target": "B",
      "weight": 12
    },
    {
      "op": "set",
      "source": "D",
      "target": "C",
      "weight": 18
    },
    {
      "op": "query",
      "source": "A",
      "target": "C"
    },
    {
      "op": "set",
      "source": "D",
      "target": "C",
      "weight": 11
    },
    {
      "op": "set",
      "source": "F",
      "target": "A",
      "weight": 5
    },
    {
      "op": "query",
      "source": "G",
      "target": "E"
    },
    {
      "op": "remove",
      "source": "D",
      "target": "F"
    },
    {
      "op": "set",
      "source": "G",
      "target": "C",
      "weight": 13
    },
    {
      "op": "query",
      "source": "E",
      "target": "A"
    },
    {
      "op": "set",
      "source": "C",
      "target": "F",
      "weight": 5
    }
  ]
}
```
-->
5,3,18,11,12

## case_3
Process this input:
```json
{
  "edges": [
    {
      "source": "A",
      "target": "B",
      "weight": 10
    },
    {
      "source": "A",
      "target": "H",
      "weight": 2
    },
    {
      "source": "B",
      "target": "A",
      "weight": 9
    },
    {
      "source": "B",
      "target": "C",
      "weight": 10
    },
    {
      "source": "C",
      "target": "B",
      "weight": 11
    },
    {
      "source": "C",
      "target": "D",
      "weight": 6
    },
    {
      "source": "C",
      "target": "H",
      "weight": 6
    },
    {
      "source": "D",
      "target": "A",
      "weight": 4
    },
    {
      "source": "D",
      "target": "B",
      "weight": 16
    },
    {
      "source": "D",
      "target": "C",
      "weight": 6
    },
    {
      "source": "D",
      "target": "E",
      "weight": 8
    },
    {
      "source": "D",
      "target": "F",
      "weight": 15
    },
    {
      "source": "D",
      "target": "H",
      "weight": 5
    },
    {
      "source": "E",
      "target": "B",
      "weight": 17
    },
    {
      "source": "E",
      "target": "D",
      "weight": 2
    },
    {
      "source": "E",
      "target": "F",
      "weight": 17
    },
    {
      "source": "F",
      "target": "A",
      "weight": 15
    },
    {
      "source": "F",
      "target": "C",
      "weight": 17
    },
    {
      "source": "F",
      "target": "E",
      "weight": 3
    },
    {
      "source": "F",
      "target": "G",
      "weight": 4
    },
    {
      "source": "G",
      "target": "F",
      "weight": 3
    },
    {
      "source": "G",
      "target": "H",
      "weight": 4
    },
    {
      "source": "H",
      "target": "A",
      "weight": 3
    },
    {
      "source": "H",
      "target": "G",
      "weight": 2
    }
  ],
  "nodes": [
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "G",
    "H"
  ],
  "operations": [
    {
      "op": "remove",
      "source": "H",
      "target": "A"
    },
    {
      "op": "set",
      "source": "G",
      "target": "C",
      "weight": 17
    },
    {
      "op": "query",
      "source": "C",
      "target": "H"
    },
    {
      "op": "set",
      "source": "D",
      "target": "C",
      "weight": 14
    },
    {
      "op": "remove",
      "source": "A",
      "target": "B"
    },
    {
      "op": "query",
      "source": "A",
      "target": "G"
    },
    {
      "op": "set",
      "source": "F",
      "target": "E",
      "weight": 14
    },
    {
      "op": "set",
      "source": "G",
      "target": "F",
      "weight": 13
    },
    {
      "op": "query",
      "source": "F",
      "target": "E"
    },
    {
      "op": "set",
      "source": "H",
      "target": "B",
      "weight": 10
    },
    {
      "op": "set",
      "source": "D",
      "target": "G",
      "weight": 13
    },
    {
      "op": "query",
      "source": "D",
      "target": "H"
    },
    {
      "op": "remove",
      "source": "H",
      "target": "G"
    },
    {
      "op": "set",
      "source": "H",
      "target": "G",
      "weight": 15
    },
    {
      "op": "query",
      "source": "E",
      "target": "F"
    },
    {
      "op": "set",
      "source": "H",
      "target": "A",
      "weight": 14
    },
    {
      "op": "remove",
      "source": "F",
      "target": "C"
    },
    {
      "op": "query",
      "source": "D",
      "target": "C"
    }
  ]
}
```
-->
6,4,14,5,17,14

## case_4
Process this input:
```json
{
  "edges": [
    {
      "source": "A",
      "target": "B",
      "weight": 10
    },
    {
      "source": "A",
      "target": "C",
      "weight": 13
    },
    {
      "source": "A",
      "target": "H",
      "weight": 17
    },
    {
      "source": "B",
      "target": "A",
      "weight": 2
    },
    {
      "source": "B",
      "target": "C",
      "weight": 8
    },
    {
      "source": "B",
      "target": "E",
      "weight": 12
    },
    {
      "source": "C",
      "target": "B",
      "weight": 17
    },
    {
      "source": "C",
      "target": "D",
      "weight": 8
    },
    {
      "source": "C",
      "target": "H",
      "weight": 4
    },
    {
      "source": "D",
      "target": "B",
      "weight": 11
    },
    {
      "source": "D",
      "target": "C",
      "weight": 9
    },
    {
      "source": "D",
      "target": "E",
      "weight": 10
    },
    {
      "source": "D",
      "target": "F",
      "weight": 11
    },
    {
      "source": "E",
      "target": "B",
      "weight": 11
    },
    {
      "source": "E",
      "target": "D",
      "weight": 10
    },
    {
      "source": "E",
      "target": "F",
      "weight": 8
    },
    {
      "source": "F",
      "target": "D",
      "weight": 3
    },
    {
      "source": "F",
      "target": "E",
      "weight": 3
    },
    {
      "source": "F",
      "target": "G",
      "weight": 10
    },
    {
      "source": "G",
      "target": "D",
      "weight": 5
    },
    {
      "source": "G",
      "target": "F",
      "weight": 2
    },
    {
      "source": "G",
      "target": "H",
      "weight": 2
    },
    {
      "source": "H",
      "target": "A",
      "weight": 11
    },
    {
      "source": "H",
      "target": "G",
      "weight": 16
    }
  ],
  "nodes": [
    "A",
    "B",
    "C",
    "D",
    "E",
    "F",
    "G",
    "H"
  ],
  "operations": [
    {
      "op": "remove",
      "source": "A",
      "target": "B"
    },
    {
      "op": "set",
      "source": "B",
      "target": "F",
      "weight": 12
    },
    {
      "op": "query",
      "source": "F",
      "target": "A"
    },
    {
      "op": "set",
      "source": "A",
      "target": "B",
      "weight": 19
    },
    {
      "op": "remove",
      "source": "B",
      "target": "E"
    },
    {
      "op": "query",
      "source": "D",
      "target": "A"
    },
    {
      "op": "set",
      "source": "A",
      "target": "E",
      "weight": 16
    },
    {
      "op": "set",
      "source": "H",
      "target": "G",
      "weight": 2
    },
    {
      "op": "query",
      "source": "D",
      "target": "G"
    },
    {
      "op": "set",
      "source": "H",
      "target": "A",
      "weight": 8
    },
    {
      "op": "set",
      "source": "E",
      "target": "A",
      "weight": 19
    },
    {
      "op": "query",
      "source": "C",
      "target": "A"
    },
    {
      "op": "remove",
      "source": "A",
      "target": "H"
    },
    {
      "op": "set",
      "source": "A",
      "target": "B",
      "weight": 4
    },
    {
      "op": "query",
      "source": "D",
      "target": "E"
    },
    {
      "op": "set",
      "source": "H",
      "target": "G",
      "weight": 8
    },
    {
      "op": "remove",
      "source": "B",
      "target": "C"
    },
    {
      "op": "query",
      "source": "B",
      "target": "A"
    },
    {
      "op": "set",
      "source": "F",
      "target": "C",
      "weight": 12
    },
    {
      "op": "set",
      "source": "F",
      "target": "A",
      "weight": 3
    }
  ]
}
```
-->
16,13,15,12,10,2
