---
name: Expert Interval Reconciliation
description: Apply long half-open interval add/remove streams
type: qa
weight: 15.0
---

# Problem

Maintain set of integer points. For each half-open `[start,end)` operation, `add` includes points and `remove` excludes points. Return canonical sorted maximal half-open intervals joined by commas, then `|length=N` for total included integer points.

# Test Cases

## case_1
Process this input:
```json
{
  "operations": [
    {
      "end": 36,
      "op": "remove",
      "start": 23
    },
    {
      "end": 26,
      "op": "add",
      "start": 9
    },
    {
      "end": 51,
      "op": "remove",
      "start": 46
    },
    {
      "end": 84,
      "op": "remove",
      "start": 66
    },
    {
      "end": 58,
      "op": "add",
      "start": 55
    },
    {
      "end": 25,
      "op": "remove",
      "start": 20
    },
    {
      "end": 65,
      "op": "add",
      "start": 54
    },
    {
      "end": 64,
      "op": "add",
      "start": 62
    },
    {
      "end": 57,
      "op": "add",
      "start": 49
    },
    {
      "end": 50,
      "op": "remove",
      "start": 41
    },
    {
      "end": 67,
      "op": "remove",
      "start": 51
    },
    {
      "end": 63,
      "op": "add",
      "start": 62
    },
    {
      "end": 72,
      "op": "add",
      "start": 69
    },
    {
      "end": 45,
      "op": "add",
      "start": 35
    },
    {
      "end": 85,
      "op": "add",
      "start": 72
    },
    {
      "end": 80,
      "op": "add",
      "start": 71
    },
    {
      "end": 64,
      "op": "remove",
      "start": 57
    },
    {
      "end": 34,
      "op": "remove",
      "start": 27
    },
    {
      "end": 72,
      "op": "remove",
      "start": 65
    },
    {
      "end": 67,
      "op": "remove",
      "start": 49
    },
    {
      "end": 18,
      "op": "add",
      "start": 10
    },
    {
      "end": 63,
      "op": "remove",
      "start": 48
    },
    {
      "end": 53,
      "op": "add",
      "start": 48
    },
    {
      "end": 88,
      "op": "remove",
      "start": 73
    },
    {
      "end": 72,
      "op": "add",
      "start": 55
    },
    {
      "end": 65,
      "op": "add",
      "start": 47
    },
    {
      "end": 32,
      "op": "remove",
      "start": 21
    },
    {
      "end": 52,
      "op": "remove",
      "start": 46
    }
  ]
}
```
-->
[9,20),[35,45),[52,73)|length=42

## case_2
Process this input:
```json
{
  "operations": [
    {
      "end": 43,
      "op": "add",
      "start": 37
    },
    {
      "end": 57,
      "op": "add",
      "start": 44
    },
    {
      "end": 71,
      "op": "remove",
      "start": 54
    },
    {
      "end": 44,
      "op": "add",
      "start": 35
    },
    {
      "end": 32,
      "op": "remove",
      "start": 18
    },
    {
      "end": 64,
      "op": "remove",
      "start": 57
    },
    {
      "end": 43,
      "op": "add",
      "start": 35
    },
    {
      "end": 30,
      "op": "remove",
      "start": 19
    },
    {
      "end": 57,
      "op": "add",
      "start": 47
    },
    {
      "end": 12,
      "op": "remove",
      "start": 4
    },
    {
      "end": 33,
      "op": "remove",
      "start": 21
    },
    {
      "end": 52,
      "op": "remove",
      "start": 40
    },
    {
      "end": 65,
      "op": "add",
      "start": 58
    },
    {
      "end": 18,
      "op": "add",
      "start": 7
    },
    {
      "end": 75,
      "op": "remove",
      "start": 61
    },
    {
      "end": 53,
      "op": "remove",
      "start": 50
    },
    {
      "end": 73,
      "op": "remove",
      "start": 72
    },
    {
      "end": 67,
      "op": "add",
      "start": 51
    },
    {
      "end": 72,
      "op": "remove",
      "start": 70
    },
    {
      "end": 62,
      "op": "remove",
      "start": 53
    },
    {
      "end": 37,
      "op": "add",
      "start": 28
    },
    {
      "end": 35,
      "op": "remove",
      "start": 25
    },
    {
      "end": 70,
      "op": "remove",
      "start": 53
    },
    {
      "end": 55,
      "op": "add",
      "start": 52
    },
    {
      "end": 14,
      "op": "remove",
      "start": 12
    },
    {
      "end": 54,
      "op": "add",
      "start": 51
    },
    {
      "end": 36,
      "op": "add",
      "start": 27
    },
    {
      "end": 7,
      "op": "add",
      "start": 4
    },
    {
      "end": 25,
      "op": "add",
      "start": 24
    },
    {
      "end": 88,
      "op": "remove",
      "start": 70
    },
    {
      "end": 74,
      "op": "remove",
      "start": 62
    }
  ]
}
```
-->
[4,12),[14,18),[24,25),[27,40),[51,55)|length=30

## case_3
Process this input:
```json
{
  "operations": [
    {
      "end": 16,
      "op": "remove",
      "start": 13
    },
    {
      "end": 68,
      "op": "remove",
      "start": 50
    },
    {
      "end": 64,
      "op": "add",
      "start": 57
    },
    {
      "end": 44,
      "op": "add",
      "start": 26
    },
    {
      "end": 28,
      "op": "remove",
      "start": 24
    },
    {
      "end": 80,
      "op": "remove",
      "start": 72
    },
    {
      "end": 16,
      "op": "add",
      "start": 4
    },
    {
      "end": 60,
      "op": "add",
      "start": 57
    },
    {
      "end": 37,
      "op": "add",
      "start": 31
    },
    {
      "end": 45,
      "op": "add",
      "start": 33
    },
    {
      "end": 35,
      "op": "add",
      "start": 20
    },
    {
      "end": 73,
      "op": "remove",
      "start": 70
    },
    {
      "end": 75,
      "op": "add",
      "start": 64
    },
    {
      "end": 63,
      "op": "add",
      "start": 59
    },
    {
      "end": 78,
      "op": "add",
      "start": 74
    },
    {
      "end": 38,
      "op": "add",
      "start": 36
    },
    {
      "end": 17,
      "op": "add",
      "start": 13
    },
    {
      "end": 10,
      "op": "add",
      "start": 6
    },
    {
      "end": 61,
      "op": "remove",
      "start": 55
    },
    {
      "end": 9,
      "op": "remove",
      "start": 0
    },
    {
      "end": 17,
      "op": "remove",
      "start": 15
    },
    {
      "end": 42,
      "op": "add",
      "start": 39
    },
    {
      "end": 49,
      "op": "remove",
      "start": 38
    },
    {
      "end": 24,
      "op": "remove",
      "start": 20
    },
    {
      "end": 77,
      "op": "remove",
      "start": 63
    },
    {
      "end": 34,
      "op": "add",
      "start": 23
    },
    {
      "end": 54,
      "op": "remove",
      "start": 53
    },
    {
      "end": 20,
      "op": "add",
      "start": 13
    },
    {
      "end": 26,
      "op": "add",
      "start": 16
    },
    {
      "end": 60,
      "op": "remove",
      "start": 42
    },
    {
      "end": 8,
      "op": "remove",
      "start": 0
    },
    {
      "end": 78,
      "op": "add",
      "start": 60
    },
    {
      "end": 32,
      "op": "add",
      "start": 30
    },
    {
      "end": 77,
      "op": "add",
      "start": 70
    }
  ]
}
```
-->
[9,38),[60,78)|length=47

## case_4
Process this input:
```json
{
  "operations": [
    {
      "end": 32,
      "op": "remove",
      "start": 14
    },
    {
      "end": 35,
      "op": "add",
      "start": 33
    },
    {
      "end": 76,
      "op": "remove",
      "start": 61
    },
    {
      "end": 23,
      "op": "add",
      "start": 10
    },
    {
      "end": 36,
      "op": "add",
      "start": 34
    },
    {
      "end": 24,
      "op": "remove",
      "start": 22
    },
    {
      "end": 76,
      "op": "remove",
      "start": 72
    },
    {
      "end": 61,
      "op": "remove",
      "start": 44
    },
    {
      "end": 80,
      "op": "remove",
      "start": 71
    },
    {
      "end": 56,
      "op": "add",
      "start": 45
    },
    {
      "end": 59,
      "op": "add",
      "start": 56
    },
    {
      "end": 41,
      "op": "add",
      "start": 39
    },
    {
      "end": 89,
      "op": "add",
      "start": 75
    },
    {
      "end": 17,
      "op": "remove",
      "start": 16
    },
    {
      "end": 29,
      "op": "remove",
      "start": 11
    },
    {
      "end": 72,
      "op": "add",
      "start": 58
    },
    {
      "end": 45,
      "op": "remove",
      "start": 43
    },
    {
      "end": 21,
      "op": "add",
      "start": 16
    },
    {
      "end": 21,
      "op": "add",
      "start": 20
    },
    {
      "end": 36,
      "op": "remove",
      "start": 19
    },
    {
      "end": 70,
      "op": "remove",
      "start": 67
    },
    {
      "end": 53,
      "op": "remove",
      "start": 37
    },
    {
      "end": 25,
      "op": "add",
      "start": 17
    },
    {
      "end": 73,
      "op": "add",
      "start": 63
    },
    {
      "end": 35,
      "op": "add",
      "start": 21
    },
    {
      "end": 72,
      "op": "remove",
      "start": 65
    },
    {
      "end": 50,
      "op": "add",
      "start": 43
    },
    {
      "end": 68,
      "op": "remove",
      "start": 53
    },
    {
      "end": 82,
      "op": "remove",
      "start": 71
    },
    {
      "end": 44,
      "op": "add",
      "start": 37
    },
    {
      "end": 13,
      "op": "add",
      "start": 5
    },
    {
      "end": 20,
      "op": "add",
      "start": 14
    },
    {
      "end": 51,
      "op": "remove",
      "start": 45
    },
    {
      "end": 76,
      "op": "add",
      "start": 64
    },
    {
      "end": 6,
      "op": "remove",
      "start": 3
    },
    {
      "end": 60,
      "op": "remove",
      "start": 51
    },
    {
      "end": 49,
      "op": "remove",
      "start": 44
    }
  ]
}
```
-->
[6,13),[14,35),[37,44),[64,76),[82,89)|length=54
