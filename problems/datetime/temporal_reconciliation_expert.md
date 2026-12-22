---
name: Expert Temporal Reconciliation
description: Reconcile offset timestamps into union duration and peak concurrency
type: qa
weight: 15.0
---

# Problem

Each session start includes explicit UTC offset and duration in minutes. Convert instants correctly. Compute total minutes covered by at least one session and maximum simultaneous active sessions. End instant is not active. Return `busy=...;peak=...`.

# Test Cases

## case_1
Process this input:
```json
{
  "sessions": [
    {
      "duration_minutes": 30,
      "id": "s00",
      "start": "2026-03-08T04:58+00:00"
    },
    {
      "duration_minutes": 37,
      "id": "s01",
      "start": "2026-03-08T04:33-05:00"
    },
    {
      "duration_minutes": 86,
      "id": "s02",
      "start": "2026-03-08T04:32-05:00"
    },
    {
      "duration_minutes": 43,
      "id": "s03",
      "start": "2026-03-08T08:18+01:00"
    },
    {
      "duration_minutes": 82,
      "id": "s04",
      "start": "2026-03-08T09:59+00:00"
    },
    {
      "duration_minutes": 62,
      "id": "s05",
      "start": "2026-03-08T00:31-05:00"
    },
    {
      "duration_minutes": 56,
      "id": "s06",
      "start": "2026-03-08T11:54+05:30"
    },
    {
      "duration_minutes": 66,
      "id": "s07",
      "start": "2026-03-08T04:13-05:00"
    },
    {
      "duration_minutes": 54,
      "id": "s08",
      "start": "2026-03-08T00:01-04:00"
    },
    {
      "duration_minutes": 25,
      "id": "s09",
      "start": "2026-03-08T07:18+00:00"
    },
    {
      "duration_minutes": 55,
      "id": "s10",
      "start": "2026-03-08T03:07-05:00"
    },
    {
      "duration_minutes": 82,
      "id": "s11",
      "start": "2026-03-08T07:48+01:00"
    },
    {
      "duration_minutes": 75,
      "id": "s12",
      "start": "2026-03-08T04:30-05:00"
    },
    {
      "duration_minutes": 29,
      "id": "s13",
      "start": "2026-03-08T03:08-04:00"
    },
    {
      "duration_minutes": 86,
      "id": "s14",
      "start": "2026-03-08T01:13-04:00"
    },
    {
      "duration_minutes": 60,
      "id": "s15",
      "start": "2026-03-08T14:19+05:30"
    },
    {
      "duration_minutes": 28,
      "id": "s16",
      "start": "2026-03-08T07:11+00:00"
    },
    {
      "duration_minutes": 25,
      "id": "s17",
      "start": "2026-03-08T06:43+00:00"
    },
    {
      "duration_minutes": 47,
      "id": "s18",
      "start": "2026-03-08T05:17+01:00"
    }
  ]
}
```
-->
busy=440;peak=6

## case_2
Process this input:
```json
{
  "sessions": [
    {
      "duration_minutes": 44,
      "id": "s00",
      "start": "2026-03-07T23:34-05:00"
    },
    {
      "duration_minutes": 37,
      "id": "s01",
      "start": "2026-03-08T02:44-04:00"
    },
    {
      "duration_minutes": 55,
      "id": "s02",
      "start": "2026-03-08T13:32+05:30"
    },
    {
      "duration_minutes": 73,
      "id": "s03",
      "start": "2026-03-08T09:21+00:00"
    },
    {
      "duration_minutes": 80,
      "id": "s04",
      "start": "2026-03-08T03:51-04:00"
    },
    {
      "duration_minutes": 44,
      "id": "s05",
      "start": "2026-03-08T12:39+05:30"
    },
    {
      "duration_minutes": 57,
      "id": "s06",
      "start": "2026-03-08T05:22+01:00"
    },
    {
      "duration_minutes": 50,
      "id": "s07",
      "start": "2026-03-08T04:39-05:00"
    },
    {
      "duration_minutes": 34,
      "id": "s08",
      "start": "2026-03-08T00:25-04:00"
    },
    {
      "duration_minutes": 39,
      "id": "s09",
      "start": "2026-03-08T12:01+05:30"
    },
    {
      "duration_minutes": 81,
      "id": "s10",
      "start": "2026-03-08T04:33-05:00"
    },
    {
      "duration_minutes": 30,
      "id": "s11",
      "start": "2026-03-08T12:32+05:30"
    },
    {
      "duration_minutes": 56,
      "id": "s12",
      "start": "2026-03-08T14:45+05:30"
    },
    {
      "duration_minutes": 73,
      "id": "s13",
      "start": "2026-03-08T15:00+05:30"
    },
    {
      "duration_minutes": 37,
      "id": "s14",
      "start": "2026-03-08T02:13-04:00"
    },
    {
      "duration_minutes": 61,
      "id": "s15",
      "start": "2026-03-08T04:04+00:00"
    },
    {
      "duration_minutes": 42,
      "id": "s16",
      "start": "2026-03-08T05:40-04:00"
    },
    {
      "duration_minutes": 86,
      "id": "s17",
      "start": "2026-03-08T00:59-05:00"
    },
    {
      "duration_minutes": 86,
      "id": "s18",
      "start": "2026-03-08T09:42+05:30"
    },
    {
      "duration_minutes": 38,
      "id": "s19",
      "start": "2026-03-08T09:45+00:00"
    },
    {
      "duration_minutes": 28,
      "id": "s20",
      "start": "2026-03-08T11:24+05:30"
    }
  ]
}
```
-->
busy=390;peak=7

## case_3
Process this input:
```json
{
  "sessions": [
    {
      "duration_minutes": 42,
      "id": "s00",
      "start": "2026-03-08T07:33+01:00"
    },
    {
      "duration_minutes": 28,
      "id": "s01",
      "start": "2026-03-08T05:45+01:00"
    },
    {
      "duration_minutes": 23,
      "id": "s02",
      "start": "2026-03-08T01:35-05:00"
    },
    {
      "duration_minutes": 54,
      "id": "s03",
      "start": "2026-03-08T11:05+05:30"
    },
    {
      "duration_minutes": 85,
      "id": "s04",
      "start": "2026-03-08T07:21+01:00"
    },
    {
      "duration_minutes": 29,
      "id": "s05",
      "start": "2026-03-08T12:28+05:30"
    },
    {
      "duration_minutes": 82,
      "id": "s06",
      "start": "2026-03-08T02:57-05:00"
    },
    {
      "duration_minutes": 64,
      "id": "s07",
      "start": "2026-03-08T00:35-04:00"
    },
    {
      "duration_minutes": 79,
      "id": "s08",
      "start": "2026-03-08T03:55-05:00"
    },
    {
      "duration_minutes": 67,
      "id": "s09",
      "start": "2026-03-08T09:45+05:30"
    },
    {
      "duration_minutes": 49,
      "id": "s10",
      "start": "2026-03-08T06:15+01:00"
    },
    {
      "duration_minutes": 21,
      "id": "s11",
      "start": "2026-03-08T05:14-04:00"
    },
    {
      "duration_minutes": 85,
      "id": "s12",
      "start": "2026-03-08T03:30-04:00"
    },
    {
      "duration_minutes": 76,
      "id": "s13",
      "start": "2026-03-08T09:10+00:00"
    },
    {
      "duration_minutes": 82,
      "id": "s14",
      "start": "2026-03-08T09:59+01:00"
    },
    {
      "duration_minutes": 27,
      "id": "s15",
      "start": "2026-03-08T08:46+00:00"
    },
    {
      "duration_minutes": 47,
      "id": "s16",
      "start": "2026-03-08T10:50+05:30"
    },
    {
      "duration_minutes": 68,
      "id": "s17",
      "start": "2026-03-08T02:49-05:00"
    },
    {
      "duration_minutes": 47,
      "id": "s18",
      "start": "2026-03-08T05:44+01:00"
    },
    {
      "duration_minutes": 77,
      "id": "s19",
      "start": "2026-03-08T13:37+05:30"
    },
    {
      "duration_minutes": 68,
      "id": "s20",
      "start": "2026-03-08T11:54+05:30"
    },
    {
      "duration_minutes": 59,
      "id": "s21",
      "start": "2026-03-08T13:35+05:30"
    },
    {
      "duration_minutes": 47,
      "id": "s22",
      "start": "2026-03-08T04:34-05:00"
    }
  ]
}
```
-->
busy=371;peak=6

## case_4
Process this input:
```json
{
  "sessions": [
    {
      "duration_minutes": 24,
      "id": "s00",
      "start": "2026-03-08T09:03+00:00"
    },
    {
      "duration_minutes": 58,
      "id": "s01",
      "start": "2026-03-08T00:16-04:00"
    },
    {
      "duration_minutes": 21,
      "id": "s02",
      "start": "2026-03-08T04:32+00:00"
    },
    {
      "duration_minutes": 56,
      "id": "s03",
      "start": "2026-03-08T09:34+05:30"
    },
    {
      "duration_minutes": 55,
      "id": "s04",
      "start": "2026-03-08T02:04-04:00"
    },
    {
      "duration_minutes": 27,
      "id": "s05",
      "start": "2026-03-08T06:01+00:00"
    },
    {
      "duration_minutes": 80,
      "id": "s06",
      "start": "2026-03-08T01:42-05:00"
    },
    {
      "duration_minutes": 82,
      "id": "s07",
      "start": "2026-03-08T01:37-04:00"
    },
    {
      "duration_minutes": 72,
      "id": "s08",
      "start": "2026-03-08T06:44+01:00"
    },
    {
      "duration_minutes": 63,
      "id": "s09",
      "start": "2026-03-08T09:55+00:00"
    },
    {
      "duration_minutes": 44,
      "id": "s10",
      "start": "2026-03-08T05:59+00:00"
    },
    {
      "duration_minutes": 29,
      "id": "s11",
      "start": "2026-03-08T13:27+05:30"
    },
    {
      "duration_minutes": 59,
      "id": "s12",
      "start": "2026-03-08T08:35+00:00"
    },
    {
      "duration_minutes": 66,
      "id": "s13",
      "start": "2026-03-08T08:53+00:00"
    },
    {
      "duration_minutes": 59,
      "id": "s14",
      "start": "2026-03-08T04:58-05:00"
    },
    {
      "duration_minutes": 75,
      "id": "s15",
      "start": "2026-03-08T02:53-05:00"
    },
    {
      "duration_minutes": 86,
      "id": "s16",
      "start": "2026-03-08T10:06+01:00"
    },
    {
      "duration_minutes": 39,
      "id": "s17",
      "start": "2026-03-08T10:15+01:00"
    },
    {
      "duration_minutes": 53,
      "id": "s18",
      "start": "2026-03-08T02:13-05:00"
    },
    {
      "duration_minutes": 34,
      "id": "s19",
      "start": "2026-03-08T01:57-05:00"
    },
    {
      "duration_minutes": 36,
      "id": "s20",
      "start": "2026-03-08T06:59+01:00"
    },
    {
      "duration_minutes": 57,
      "id": "s21",
      "start": "2026-03-08T09:57+00:00"
    },
    {
      "duration_minutes": 86,
      "id": "s22",
      "start": "2026-03-08T06:27+01:00"
    },
    {
      "duration_minutes": 36,
      "id": "s23",
      "start": "2026-03-08T04:39-04:00"
    },
    {
      "duration_minutes": 55,
      "id": "s24",
      "start": "2026-03-08T06:47+01:00"
    }
  ]
}
```
-->
busy=401;peak=8
