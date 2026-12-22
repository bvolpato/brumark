---
name: Expert Ledger Replay
description: Replay duplicate-safe financial events with one-time reversals
type: qa
weight: 15.0
---

# Problem

Replay events in order. Ignore any event whose `id` was already seen. Credits add, debits subtract, and transfers subtract from source while adding to target. A `reverse` event negates target event effect only if target was previously applied and was not already reversed. Return balances sorted by account as `A=...;B=...`.

# Test Cases

## case_1
Process this input:
```json
{
  "balances": {
    "A": 102,
    "B": 75,
    "C": 72,
    "D": 104,
    "E": 64
  },
  "events": [
    {
      "account": "D",
      "amount": 25,
      "id": "e00",
      "op": "credit"
    },
    {
      "amount": 30,
      "id": "e01",
      "op": "transfer",
      "source": "A",
      "target": "D"
    },
    {
      "account": "C",
      "amount": 14,
      "id": "e02",
      "op": "debit"
    },
    {
      "amount": 10,
      "id": "e03",
      "op": "transfer",
      "source": "E",
      "target": "C"
    },
    {
      "account": "E",
      "amount": 15,
      "id": "e04",
      "op": "debit"
    },
    {
      "amount": 14,
      "id": "e05",
      "op": "transfer",
      "source": "A",
      "target": "E"
    },
    {
      "amount": 14,
      "id": "e05",
      "op": "transfer",
      "source": "A",
      "target": "E"
    },
    {
      "account": "D",
      "amount": 39,
      "id": "e06",
      "op": "debit"
    },
    {
      "account": "D",
      "amount": 7,
      "id": "e07",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 20,
      "id": "e08",
      "op": "credit"
    },
    {
      "id": "r08",
      "op": "reverse",
      "target": "e07"
    },
    {
      "amount": 31,
      "id": "e09",
      "op": "transfer",
      "source": "D",
      "target": "C"
    },
    {
      "account": "E",
      "amount": 10,
      "id": "e10",
      "op": "credit"
    },
    {
      "amount": 32,
      "id": "e11",
      "op": "transfer",
      "source": "C",
      "target": "E"
    },
    {
      "amount": 10,
      "id": "e12",
      "op": "transfer",
      "source": "D",
      "target": "A"
    },
    {
      "account": "D",
      "amount": 6,
      "id": "e13",
      "op": "credit"
    },
    {
      "account": "D",
      "amount": 6,
      "id": "e13",
      "op": "credit"
    },
    {
      "amount": 21,
      "id": "e14",
      "op": "transfer",
      "source": "D",
      "target": "B"
    },
    {
      "account": "C",
      "amount": 29,
      "id": "e15",
      "op": "credit"
    },
    {
      "account": "B",
      "amount": 41,
      "id": "e16",
      "op": "debit"
    },
    {
      "id": "r16",
      "op": "reverse",
      "target": "e08"
    },
    {
      "account": "A",
      "amount": 13,
      "id": "e17",
      "op": "debit"
    },
    {
      "account": "B",
      "amount": 37,
      "id": "e18",
      "op": "debit"
    },
    {
      "account": "E",
      "amount": 10,
      "id": "e19",
      "op": "credit"
    },
    {
      "account": "D",
      "amount": 21,
      "id": "e20",
      "op": "debit"
    },
    {
      "amount": 8,
      "id": "e21",
      "op": "transfer",
      "source": "D",
      "target": "E"
    },
    {
      "id": "r21",
      "op": "reverse",
      "target": "e04"
    },
    {
      "amount": 39,
      "id": "e22",
      "op": "transfer",
      "source": "A",
      "target": "E"
    },
    {
      "account": "E",
      "amount": 28,
      "id": "e23",
      "op": "credit"
    }
  ]
}
```
-->
A=16;B=18;C=96;D=35;E=195

## case_2
Process this input:
```json
{
  "balances": {
    "A": 149,
    "B": 157,
    "C": 140,
    "D": 104,
    "E": 86
  },
  "events": [
    {
      "amount": 33,
      "id": "e00",
      "op": "transfer",
      "source": "D",
      "target": "A"
    },
    {
      "account": "C",
      "amount": 30,
      "id": "e01",
      "op": "debit"
    },
    {
      "account": "C",
      "amount": 11,
      "id": "e02",
      "op": "credit"
    },
    {
      "account": "E",
      "amount": 32,
      "id": "e03",
      "op": "credit"
    },
    {
      "account": "E",
      "amount": 8,
      "id": "e04",
      "op": "debit"
    },
    {
      "amount": 32,
      "id": "e05",
      "op": "transfer",
      "source": "A",
      "target": "B"
    },
    {
      "amount": 32,
      "id": "e05",
      "op": "transfer",
      "source": "A",
      "target": "B"
    },
    {
      "amount": 24,
      "id": "e06",
      "op": "transfer",
      "source": "C",
      "target": "B"
    },
    {
      "amount": 8,
      "id": "e07",
      "op": "transfer",
      "source": "E",
      "target": "B"
    },
    {
      "account": "B",
      "amount": 35,
      "id": "e08",
      "op": "debit"
    },
    {
      "id": "r08",
      "op": "reverse",
      "target": "e05"
    },
    {
      "account": "D",
      "amount": 43,
      "id": "e09",
      "op": "debit"
    },
    {
      "amount": 21,
      "id": "e10",
      "op": "transfer",
      "source": "A",
      "target": "B"
    },
    {
      "account": "C",
      "amount": 10,
      "id": "e11",
      "op": "debit"
    },
    {
      "account": "D",
      "amount": 34,
      "id": "e12",
      "op": "debit"
    },
    {
      "amount": 6,
      "id": "e13",
      "op": "transfer",
      "source": "D",
      "target": "C"
    },
    {
      "amount": 6,
      "id": "e13",
      "op": "transfer",
      "source": "D",
      "target": "C"
    },
    {
      "account": "A",
      "amount": 41,
      "id": "e14",
      "op": "debit"
    },
    {
      "account": "A",
      "amount": 16,
      "id": "e15",
      "op": "credit"
    },
    {
      "account": "E",
      "amount": 17,
      "id": "e16",
      "op": "debit"
    },
    {
      "id": "r16",
      "op": "reverse",
      "target": "e02"
    },
    {
      "account": "D",
      "amount": 10,
      "id": "e17",
      "op": "credit"
    },
    {
      "amount": 11,
      "id": "e18",
      "op": "transfer",
      "source": "C",
      "target": "E"
    },
    {
      "account": "E",
      "amount": 34,
      "id": "e19",
      "op": "credit"
    },
    {
      "amount": 5,
      "id": "e20",
      "op": "transfer",
      "source": "A",
      "target": "E"
    },
    {
      "amount": 20,
      "id": "e21",
      "op": "transfer",
      "source": "E",
      "target": "A"
    },
    {
      "id": "r21",
      "op": "reverse",
      "target": "e21"
    },
    {
      "amount": 29,
      "id": "e22",
      "op": "transfer",
      "source": "D",
      "target": "B"
    },
    {
      "account": "D",
      "amount": 36,
      "id": "e23",
      "op": "credit"
    },
    {
      "account": "D",
      "amount": 39,
      "id": "e24",
      "op": "debit"
    },
    {
      "account": "B",
      "amount": 17,
      "id": "e25",
      "op": "debit"
    },
    {
      "account": "A",
      "amount": 14,
      "id": "e26",
      "op": "debit"
    }
  ]
}
```
-->
A=117;B=187;C=71;D=-34;E=135

## case_3
Process this input:
```json
{
  "balances": {
    "A": 141,
    "B": 60,
    "C": 136,
    "D": 144,
    "E": 64
  },
  "events": [
    {
      "account": "B",
      "amount": 41,
      "id": "e00",
      "op": "debit"
    },
    {
      "account": "B",
      "amount": 21,
      "id": "e01",
      "op": "credit"
    },
    {
      "amount": 10,
      "id": "e02",
      "op": "transfer",
      "source": "D",
      "target": "E"
    },
    {
      "account": "A",
      "amount": 7,
      "id": "e03",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 29,
      "id": "e04",
      "op": "debit"
    },
    {
      "amount": 30,
      "id": "e05",
      "op": "transfer",
      "source": "C",
      "target": "B"
    },
    {
      "amount": 30,
      "id": "e05",
      "op": "transfer",
      "source": "C",
      "target": "B"
    },
    {
      "amount": 16,
      "id": "e06",
      "op": "transfer",
      "source": "D",
      "target": "E"
    },
    {
      "account": "C",
      "amount": 13,
      "id": "e07",
      "op": "credit"
    },
    {
      "account": "D",
      "amount": 40,
      "id": "e08",
      "op": "credit"
    },
    {
      "id": "r08",
      "op": "reverse",
      "target": "e04"
    },
    {
      "account": "E",
      "amount": 14,
      "id": "e09",
      "op": "debit"
    },
    {
      "amount": 28,
      "id": "e10",
      "op": "transfer",
      "source": "E",
      "target": "D"
    },
    {
      "account": "B",
      "amount": 44,
      "id": "e11",
      "op": "debit"
    },
    {
      "amount": 16,
      "id": "e12",
      "op": "transfer",
      "source": "E",
      "target": "B"
    },
    {
      "account": "A",
      "amount": 15,
      "id": "e13",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 15,
      "id": "e13",
      "op": "credit"
    },
    {
      "account": "B",
      "amount": 15,
      "id": "e14",
      "op": "credit"
    },
    {
      "account": "C",
      "amount": 11,
      "id": "e15",
      "op": "credit"
    },
    {
      "account": "E",
      "amount": 11,
      "id": "e16",
      "op": "debit"
    },
    {
      "id": "r16",
      "op": "reverse",
      "target": "e16"
    },
    {
      "account": "A",
      "amount": 10,
      "id": "e17",
      "op": "debit"
    },
    {
      "account": "E",
      "amount": 9,
      "id": "e18",
      "op": "credit"
    },
    {
      "account": "C",
      "amount": 40,
      "id": "e19",
      "op": "debit"
    },
    {
      "account": "B",
      "amount": 10,
      "id": "e20",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 42,
      "id": "e21",
      "op": "credit"
    },
    {
      "id": "r21",
      "op": "reverse",
      "target": "e13"
    },
    {
      "account": "B",
      "amount": 17,
      "id": "e22",
      "op": "credit"
    },
    {
      "account": "C",
      "amount": 34,
      "id": "e23",
      "op": "debit"
    },
    {
      "account": "A",
      "amount": 27,
      "id": "e24",
      "op": "debit"
    },
    {
      "account": "C",
      "amount": 22,
      "id": "e25",
      "op": "debit"
    },
    {
      "amount": 19,
      "id": "e26",
      "op": "transfer",
      "source": "B",
      "target": "C"
    },
    {
      "account": "D",
      "amount": 28,
      "id": "e27",
      "op": "debit"
    },
    {
      "amount": 21,
      "id": "e28",
      "op": "transfer",
      "source": "E",
      "target": "A"
    },
    {
      "account": "E",
      "amount": 38,
      "id": "e29",
      "op": "debit"
    }
  ]
}
```
-->
A=174;B=65;C=53;D=158;E=-18

## case_4
Process this input:
```json
{
  "balances": {
    "A": 66,
    "B": 81,
    "C": 155,
    "D": 111,
    "E": 148
  },
  "events": [
    {
      "account": "A",
      "amount": 29,
      "id": "e00",
      "op": "debit"
    },
    {
      "amount": 23,
      "id": "e01",
      "op": "transfer",
      "source": "D",
      "target": "B"
    },
    {
      "amount": 6,
      "id": "e02",
      "op": "transfer",
      "source": "A",
      "target": "B"
    },
    {
      "amount": 7,
      "id": "e03",
      "op": "transfer",
      "source": "B",
      "target": "E"
    },
    {
      "account": "B",
      "amount": 45,
      "id": "e04",
      "op": "debit"
    },
    {
      "account": "A",
      "amount": 45,
      "id": "e05",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 45,
      "id": "e05",
      "op": "credit"
    },
    {
      "account": "E",
      "amount": 25,
      "id": "e06",
      "op": "credit"
    },
    {
      "account": "C",
      "amount": 25,
      "id": "e07",
      "op": "credit"
    },
    {
      "amount": 28,
      "id": "e08",
      "op": "transfer",
      "source": "C",
      "target": "D"
    },
    {
      "id": "r08",
      "op": "reverse",
      "target": "e07"
    },
    {
      "account": "A",
      "amount": 26,
      "id": "e09",
      "op": "credit"
    },
    {
      "account": "B",
      "amount": 28,
      "id": "e10",
      "op": "debit"
    },
    {
      "account": "B",
      "amount": 24,
      "id": "e11",
      "op": "debit"
    },
    {
      "amount": 20,
      "id": "e12",
      "op": "transfer",
      "source": "D",
      "target": "A"
    },
    {
      "account": "C",
      "amount": 3,
      "id": "e13",
      "op": "debit"
    },
    {
      "account": "C",
      "amount": 3,
      "id": "e13",
      "op": "debit"
    },
    {
      "account": "E",
      "amount": 35,
      "id": "e14",
      "op": "credit"
    },
    {
      "account": "B",
      "amount": 13,
      "id": "e15",
      "op": "credit"
    },
    {
      "account": "C",
      "amount": 40,
      "id": "e16",
      "op": "credit"
    },
    {
      "id": "r16",
      "op": "reverse",
      "target": "e03"
    },
    {
      "account": "D",
      "amount": 43,
      "id": "e17",
      "op": "debit"
    },
    {
      "account": "A",
      "amount": 24,
      "id": "e18",
      "op": "credit"
    },
    {
      "account": "C",
      "amount": 19,
      "id": "e19",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 4,
      "id": "e20",
      "op": "debit"
    },
    {
      "account": "C",
      "amount": 35,
      "id": "e21",
      "op": "debit"
    },
    {
      "id": "r21",
      "op": "reverse",
      "target": "e00"
    },
    {
      "account": "D",
      "amount": 20,
      "id": "e22",
      "op": "credit"
    },
    {
      "account": "A",
      "amount": 34,
      "id": "e23",
      "op": "credit"
    },
    {
      "amount": 22,
      "id": "e24",
      "op": "transfer",
      "source": "B",
      "target": "C"
    },
    {
      "account": "A",
      "amount": 12,
      "id": "e25",
      "op": "debit"
    },
    {
      "account": "B",
      "amount": 22,
      "id": "e26",
      "op": "debit"
    },
    {
      "amount": 32,
      "id": "e27",
      "op": "transfer",
      "source": "E",
      "target": "D"
    },
    {
      "account": "D",
      "amount": 36,
      "id": "e28",
      "op": "credit"
    },
    {
      "account": "E",
      "amount": 39,
      "id": "e29",
      "op": "debit"
    },
    {
      "account": "A",
      "amount": 12,
      "id": "e30",
      "op": "debit"
    },
    {
      "account": "D",
      "amount": 42,
      "id": "e31",
      "op": "debit"
    },
    {
      "account": "E",
      "amount": 39,
      "id": "e32",
      "op": "debit"
    }
  ]
}
```
-->
A=181;B=-18;C=170;D=99;E=98
