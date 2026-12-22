---
name: Expert Windowed Event Aggregation
description: Aggregate deduplicated account events over overlapping windows
type: qa
weight: 15.0
---

# Problem

Deduplicate events by `id`, keeping first listed occurrence. For each inclusive `[start,end]` window sum `delta` by account across deduplicated events whose `ts` falls inside window. Return windows in listed order as `start-end:A=...,B=...,C=...` separated by semicolons.

# Test Cases

## case_1
Process this input:
```json
{
  "events": [
    {
      "account": "B",
      "delta": 1,
      "id": "e08",
      "ts": 23
    },
    {
      "account": "A",
      "delta": -6,
      "id": "e06",
      "ts": 7
    },
    {
      "account": "C",
      "delta": -6,
      "id": "e23",
      "ts": 118
    },
    {
      "account": "B",
      "delta": 27,
      "id": "e27",
      "ts": 47
    },
    {
      "account": "B",
      "delta": 9,
      "id": "e32",
      "ts": 81
    },
    {
      "account": "A",
      "delta": -5,
      "id": "e00",
      "ts": 94
    },
    {
      "account": "C",
      "delta": 14,
      "id": "e18",
      "ts": 61
    },
    {
      "account": "C",
      "delta": 22,
      "id": "e29",
      "ts": 95
    },
    {
      "account": "A",
      "delta": 21,
      "id": "e31",
      "ts": 78
    },
    {
      "account": "C",
      "delta": -7,
      "id": "e07",
      "ts": 93
    },
    {
      "account": "A",
      "delta": 26,
      "id": "e02",
      "ts": 32
    },
    {
      "account": "C",
      "delta": -12,
      "id": "e19",
      "ts": 65
    },
    {
      "account": "C",
      "delta": 20,
      "id": "e20",
      "ts": 3
    },
    {
      "account": "B",
      "delta": 2,
      "id": "e25",
      "ts": 116
    },
    {
      "account": "A",
      "delta": -17,
      "id": "e15",
      "ts": 91
    },
    {
      "account": "A",
      "delta": -8,
      "id": "e37",
      "ts": 35
    },
    {
      "account": "A",
      "delta": 18,
      "id": "e21",
      "ts": 43
    },
    {
      "account": "A",
      "delta": 2,
      "id": "e28",
      "ts": 94
    },
    {
      "account": "A",
      "delta": 21,
      "id": "e31",
      "ts": 78
    },
    {
      "account": "A",
      "delta": 19,
      "id": "e03",
      "ts": 40
    },
    {
      "account": "A",
      "delta": 1,
      "id": "e22",
      "ts": 108
    },
    {
      "account": "A",
      "delta": -14,
      "id": "e11",
      "ts": 54
    },
    {
      "account": "A",
      "delta": 12,
      "id": "e35",
      "ts": 7
    },
    {
      "account": "C",
      "delta": -2,
      "id": "e36",
      "ts": 75
    },
    {
      "account": "A",
      "delta": 14,
      "id": "e24",
      "ts": 50
    },
    {
      "account": "B",
      "delta": -7,
      "id": "e14",
      "ts": 118
    },
    {
      "account": "C",
      "delta": -13,
      "id": "e34",
      "ts": 11
    },
    {
      "account": "B",
      "delta": 23,
      "id": "e13",
      "ts": 114
    },
    {
      "account": "C",
      "delta": -7,
      "id": "e07",
      "ts": 93
    },
    {
      "account": "B",
      "delta": 0,
      "id": "e04",
      "ts": 110
    },
    {
      "account": "B",
      "delta": 10,
      "id": "e10",
      "ts": 63
    },
    {
      "account": "C",
      "delta": -12,
      "id": "e19",
      "ts": 65
    },
    {
      "account": "B",
      "delta": 28,
      "id": "e33",
      "ts": 68
    },
    {
      "account": "A",
      "delta": 26,
      "id": "e16",
      "ts": 112
    },
    {
      "account": "A",
      "delta": 9,
      "id": "e01",
      "ts": 107
    },
    {
      "account": "A",
      "delta": 10,
      "id": "e05",
      "ts": 78
    },
    {
      "account": "B",
      "delta": -13,
      "id": "e30",
      "ts": 2
    },
    {
      "account": "C",
      "delta": -18,
      "id": "e26",
      "ts": 44
    },
    {
      "account": "C",
      "delta": -14,
      "id": "e12",
      "ts": 49
    },
    {
      "account": "C",
      "delta": 26,
      "id": "e17",
      "ts": 78
    },
    {
      "account": "A",
      "delta": 16,
      "id": "e09",
      "ts": 20
    }
  ],
  "windows": [
    [
      0,
      29
    ],
    [
      20,
      54
    ],
    [
      45,
      79
    ],
    [
      70,
      109
    ],
    [
      90,
      119
    ]
  ]
}
```
-->
0-29:A=22,B=-12,C=7;20-54:A=71,B=28,C=-32;45-79:A=31,B=65,C=12;70-109:A=21,B=9,C=39;90-119:A=16,B=18,C=9

## case_2
Process this input:
```json
{
  "events": [
    {
      "account": "B",
      "delta": 9,
      "id": "e29",
      "ts": 102
    },
    {
      "account": "B",
      "delta": -12,
      "id": "e19",
      "ts": 29
    },
    {
      "account": "B",
      "delta": 28,
      "id": "e41",
      "ts": 9
    },
    {
      "account": "A",
      "delta": -9,
      "id": "e18",
      "ts": 88
    },
    {
      "account": "A",
      "delta": -4,
      "id": "e36",
      "ts": 119
    },
    {
      "account": "C",
      "delta": 6,
      "id": "e39",
      "ts": 11
    },
    {
      "account": "B",
      "delta": 8,
      "id": "e28",
      "ts": 77
    },
    {
      "account": "B",
      "delta": 11,
      "id": "e00",
      "ts": 3
    },
    {
      "account": "A",
      "delta": 14,
      "id": "e23",
      "ts": 39
    },
    {
      "account": "A",
      "delta": -12,
      "id": "e37",
      "ts": 3
    },
    {
      "account": "B",
      "delta": 7,
      "id": "e24",
      "ts": 71
    },
    {
      "account": "A",
      "delta": 14,
      "id": "e14",
      "ts": 94
    },
    {
      "account": "C",
      "delta": -15,
      "id": "e21",
      "ts": 40
    },
    {
      "account": "B",
      "delta": -18,
      "id": "e38",
      "ts": 19
    },
    {
      "account": "B",
      "delta": 28,
      "id": "e07",
      "ts": 11
    },
    {
      "account": "B",
      "delta": 18,
      "id": "e31",
      "ts": 16
    },
    {
      "account": "A",
      "delta": -7,
      "id": "e33",
      "ts": 11
    },
    {
      "account": "A",
      "delta": 22,
      "id": "e32",
      "ts": 41
    },
    {
      "account": "C",
      "delta": 13,
      "id": "e25",
      "ts": 77
    },
    {
      "account": "B",
      "delta": 18,
      "id": "e31",
      "ts": 16
    },
    {
      "account": "C",
      "delta": 12,
      "id": "e30",
      "ts": 96
    },
    {
      "account": "C",
      "delta": 20,
      "id": "e40",
      "ts": 62
    },
    {
      "account": "A",
      "delta": -15,
      "id": "e10",
      "ts": 59
    },
    {
      "account": "C",
      "delta": -2,
      "id": "e16",
      "ts": 50
    },
    {
      "account": "B",
      "delta": -12,
      "id": "e19",
      "ts": 29
    },
    {
      "account": "C",
      "delta": 17,
      "id": "e11",
      "ts": 54
    },
    {
      "account": "B",
      "delta": -5,
      "id": "e04",
      "ts": 87
    },
    {
      "account": "C",
      "delta": -2,
      "id": "e35",
      "ts": 113
    },
    {
      "account": "C",
      "delta": 4,
      "id": "e27",
      "ts": 113
    },
    {
      "account": "B",
      "delta": 15,
      "id": "e15",
      "ts": 45
    },
    {
      "account": "B",
      "delta": 3,
      "id": "e34",
      "ts": 18
    },
    {
      "account": "A",
      "delta": 14,
      "id": "e02",
      "ts": 57
    },
    {
      "account": "B",
      "delta": -10,
      "id": "e01",
      "ts": 14
    },
    {
      "account": "B",
      "delta": -13,
      "id": "e09",
      "ts": 14
    },
    {
      "account": "C",
      "delta": 14,
      "id": "e05",
      "ts": 52
    },
    {
      "account": "B",
      "delta": -7,
      "id": "e17",
      "ts": 7
    },
    {
      "account": "C",
      "delta": 8,
      "id": "e06",
      "ts": 46
    },
    {
      "account": "B",
      "delta": 1,
      "id": "e12",
      "ts": 9
    },
    {
      "account": "C",
      "delta": 25,
      "id": "e08",
      "ts": 27
    },
    {
      "account": "C",
      "delta": -17,
      "id": "e13",
      "ts": 14
    },
    {
      "account": "A",
      "delta": -1,
      "id": "e26",
      "ts": 102
    },
    {
      "account": "B",
      "delta": 28,
      "id": "e07",
      "ts": 11
    },
    {
      "account": "A",
      "delta": -9,
      "id": "e03",
      "ts": 33
    },
    {
      "account": "A",
      "delta": 21,
      "id": "e20",
      "ts": 102
    },
    {
      "account": "C",
      "delta": -15,
      "id": "e22",
      "ts": 20
    }
  ],
  "windows": [
    [
      0,
      29
    ],
    [
      20,
      54
    ],
    [
      45,
      79
    ],
    [
      70,
      109
    ],
    [
      90,
      119
    ]
  ]
}
```
-->
0-29:A=-19,B=29,C=-1;20-54:A=27,B=3,C=32;45-79:A=-1,B=30,C=70;70-109:A=25,B=19,C=25;90-119:A=30,B=9,C=14

## case_3
Process this input:
```json
{
  "events": [
    {
      "account": "B",
      "delta": 27,
      "id": "e01",
      "ts": 18
    },
    {
      "account": "C",
      "delta": -9,
      "id": "e13",
      "ts": 27
    },
    {
      "account": "A",
      "delta": 18,
      "id": "e30",
      "ts": 89
    },
    {
      "account": "A",
      "delta": 19,
      "id": "e05",
      "ts": 109
    },
    {
      "account": "C",
      "delta": 2,
      "id": "e16",
      "ts": 34
    },
    {
      "account": "C",
      "delta": 28,
      "id": "e27",
      "ts": 90
    },
    {
      "account": "A",
      "delta": 19,
      "id": "e02",
      "ts": 31
    },
    {
      "account": "C",
      "delta": 20,
      "id": "e36",
      "ts": 68
    },
    {
      "account": "A",
      "delta": 12,
      "id": "e15",
      "ts": 2
    },
    {
      "account": "A",
      "delta": -14,
      "id": "e32",
      "ts": 104
    },
    {
      "account": "C",
      "delta": 5,
      "id": "e45",
      "ts": 75
    },
    {
      "account": "A",
      "delta": 27,
      "id": "e20",
      "ts": 43
    },
    {
      "account": "C",
      "delta": 21,
      "id": "e18",
      "ts": 29
    },
    {
      "account": "A",
      "delta": 11,
      "id": "e44",
      "ts": 67
    },
    {
      "account": "A",
      "delta": 7,
      "id": "e24",
      "ts": 100
    },
    {
      "account": "B",
      "delta": 18,
      "id": "e17",
      "ts": 74
    },
    {
      "account": "C",
      "delta": -10,
      "id": "e33",
      "ts": 27
    },
    {
      "account": "B",
      "delta": -6,
      "id": "e41",
      "ts": 63
    },
    {
      "account": "B",
      "delta": 0,
      "id": "e10",
      "ts": 119
    },
    {
      "account": "B",
      "delta": 1,
      "id": "e35",
      "ts": 7
    },
    {
      "account": "C",
      "delta": -8,
      "id": "e42",
      "ts": 71
    },
    {
      "account": "C",
      "delta": -7,
      "id": "e26",
      "ts": 37
    },
    {
      "account": "B",
      "delta": -7,
      "id": "e11",
      "ts": 20
    },
    {
      "account": "B",
      "delta": 19,
      "id": "e37",
      "ts": 28
    },
    {
      "account": "A",
      "delta": 1,
      "id": "e19",
      "ts": 38
    },
    {
      "account": "B",
      "delta": 4,
      "id": "e14",
      "ts": 70
    },
    {
      "account": "B",
      "delta": -6,
      "id": "e31",
      "ts": 24
    },
    {
      "account": "C",
      "delta": 11,
      "id": "e22",
      "ts": 40
    },
    {
      "account": "A",
      "delta": 20,
      "id": "e25",
      "ts": 67
    },
    {
      "account": "B",
      "delta": 28,
      "id": "e00",
      "ts": 23
    },
    {
      "account": "B",
      "delta": 8,
      "id": "e28",
      "ts": 69
    },
    {
      "account": "B",
      "delta": 14,
      "id": "e07",
      "ts": 40
    },
    {
      "account": "A",
      "delta": 25,
      "id": "e43",
      "ts": 90
    },
    {
      "account": "C",
      "delta": 14,
      "id": "e08",
      "ts": 41
    },
    {
      "account": "C",
      "delta": -11,
      "id": "e21",
      "ts": 21
    },
    {
      "account": "B",
      "delta": -10,
      "id": "e06",
      "ts": 97
    },
    {
      "account": "A",
      "delta": 1,
      "id": "e19",
      "ts": 38
    },
    {
      "account": "A",
      "delta": -14,
      "id": "e04",
      "ts": 43
    },
    {
      "account": "A",
      "delta": 28,
      "id": "e39",
      "ts": 24
    },
    {
      "account": "B",
      "delta": -2,
      "id": "e40",
      "ts": 106
    },
    {
      "account": "B",
      "delta": -16,
      "id": "e38",
      "ts": 18
    },
    {
      "account": "A",
      "delta": -8,
      "id": "e12",
      "ts": 30
    },
    {
      "account": "B",
      "delta": 13,
      "id": "e29",
      "ts": 91
    },
    {
      "account": "B",
      "delta": -6,
      "id": "e23",
      "ts": 108
    },
    {
      "account": "B",
      "delta": 16,
      "id": "e09",
      "ts": 57
    },
    {
      "account": "B",
      "delta": 27,
      "id": "e03",
      "ts": 67
    },
    {
      "account": "B",
      "delta": 14,
      "id": "e07",
      "ts": 40
    },
    {
      "account": "B",
      "delta": -16,
      "id": "e34",
      "ts": 15
    },
    {
      "account": "B",
      "delta": -6,
      "id": "e31",
      "ts": 24
    }
  ],
  "windows": [
    [
      0,
      29
    ],
    [
      20,
      54
    ],
    [
      45,
      79
    ],
    [
      70,
      109
    ],
    [
      90,
      119
    ]
  ]
}
```
-->
0-29:A=40,B=30,C=-9;20-54:A=53,B=48,C=11;45-79:A=31,B=67,C=17;70-109:A=55,B=17,C=25;90-119:A=37,B=-5,C=28

## case_4
Process this input:
```json
{
  "events": [
    {
      "account": "C",
      "delta": -5,
      "id": "e14",
      "ts": 106
    },
    {
      "account": "B",
      "delta": 1,
      "id": "e30",
      "ts": 104
    },
    {
      "account": "C",
      "delta": -18,
      "id": "e32",
      "ts": 71
    },
    {
      "account": "B",
      "delta": 8,
      "id": "e27",
      "ts": 89
    },
    {
      "account": "C",
      "delta": -14,
      "id": "e21",
      "ts": 1
    },
    {
      "account": "A",
      "delta": 20,
      "id": "e48",
      "ts": 27
    },
    {
      "account": "B",
      "delta": 17,
      "id": "e16",
      "ts": 94
    },
    {
      "account": "C",
      "delta": -8,
      "id": "e35",
      "ts": 34
    },
    {
      "account": "C",
      "delta": 28,
      "id": "e47",
      "ts": 14
    },
    {
      "account": "A",
      "delta": -14,
      "id": "e00",
      "ts": 67
    },
    {
      "account": "A",
      "delta": 20,
      "id": "e24",
      "ts": 56
    },
    {
      "account": "C",
      "delta": -4,
      "id": "e13",
      "ts": 2
    },
    {
      "account": "A",
      "delta": 3,
      "id": "e08",
      "ts": 117
    },
    {
      "account": "A",
      "delta": 5,
      "id": "e07",
      "ts": 15
    },
    {
      "account": "A",
      "delta": -7,
      "id": "e17",
      "ts": 81
    },
    {
      "account": "B",
      "delta": 0,
      "id": "e23",
      "ts": 104
    },
    {
      "account": "C",
      "delta": -18,
      "id": "e03",
      "ts": 88
    },
    {
      "account": "A",
      "delta": 23,
      "id": "e18",
      "ts": 16
    },
    {
      "account": "A",
      "delta": -12,
      "id": "e43",
      "ts": 2
    },
    {
      "account": "A",
      "delta": 28,
      "id": "e04",
      "ts": 7
    },
    {
      "account": "B",
      "delta": -9,
      "id": "e05",
      "ts": 73
    },
    {
      "account": "A",
      "delta": 13,
      "id": "e44",
      "ts": 45
    },
    {
      "account": "C",
      "delta": -14,
      "id": "e40",
      "ts": 61
    },
    {
      "account": "B",
      "delta": -8,
      "id": "e34",
      "ts": 100
    },
    {
      "account": "A",
      "delta": 16,
      "id": "e12",
      "ts": 59
    },
    {
      "account": "B",
      "delta": -10,
      "id": "e26",
      "ts": 72
    },
    {
      "account": "A",
      "delta": 16,
      "id": "e36",
      "ts": 52
    },
    {
      "account": "A",
      "delta": -6,
      "id": "e38",
      "ts": 74
    },
    {
      "account": "C",
      "delta": 21,
      "id": "e15",
      "ts": 117
    },
    {
      "account": "A",
      "delta": -11,
      "id": "e41",
      "ts": 7
    },
    {
      "account": "B",
      "delta": -6,
      "id": "e11",
      "ts": 95
    },
    {
      "account": "B",
      "delta": 20,
      "id": "e06",
      "ts": 96
    },
    {
      "account": "A",
      "delta": 5,
      "id": "e07",
      "ts": 15
    },
    {
      "account": "B",
      "delta": -3,
      "id": "e22",
      "ts": 85
    },
    {
      "account": "C",
      "delta": 5,
      "id": "e20",
      "ts": 94
    },
    {
      "account": "A",
      "delta": 9,
      "id": "e45",
      "ts": 119
    },
    {
      "account": "C",
      "delta": 18,
      "id": "e01",
      "ts": 15
    },
    {
      "account": "C",
      "delta": 25,
      "id": "e09",
      "ts": 100
    },
    {
      "account": "C",
      "delta": 11,
      "id": "e19",
      "ts": 87
    },
    {
      "account": "A",
      "delta": 1,
      "id": "e02",
      "ts": 20
    },
    {
      "account": "A",
      "delta": 25,
      "id": "e49",
      "ts": 118
    },
    {
      "account": "B",
      "delta": 24,
      "id": "e28",
      "ts": 82
    },
    {
      "account": "A",
      "delta": 9,
      "id": "e42",
      "ts": 16
    },
    {
      "account": "C",
      "delta": -11,
      "id": "e46",
      "ts": 21
    },
    {
      "account": "C",
      "delta": 2,
      "id": "e39",
      "ts": 6
    },
    {
      "account": "A",
      "delta": 19,
      "id": "e29",
      "ts": 84
    },
    {
      "account": "A",
      "delta": 9,
      "id": "e33",
      "ts": 93
    },
    {
      "account": "A",
      "delta": -18,
      "id": "e31",
      "ts": 58
    },
    {
      "account": "A",
      "delta": 5,
      "id": "e25",
      "ts": 46
    },
    {
      "account": "A",
      "delta": -18,
      "id": "e31",
      "ts": 58
    },
    {
      "account": "C",
      "delta": 11,
      "id": "e19",
      "ts": 87
    },
    {
      "account": "B",
      "delta": 12,
      "id": "e37",
      "ts": 49
    },
    {
      "account": "B",
      "delta": 17,
      "id": "e10",
      "ts": 61
    }
  ],
  "windows": [
    [
      0,
      29
    ],
    [
      20,
      54
    ],
    [
      45,
      79
    ],
    [
      70,
      109
    ],
    [
      90,
      119
    ]
  ]
}
```
-->
0-29:A=63,B=0,C=19;20-54:A=55,B=12,C=-19;45-79:A=32,B=10,C=-32;70-109:A=15,B=34,C=0;90-119:A=46,B=24,C=46
