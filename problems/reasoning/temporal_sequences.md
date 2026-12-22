---
name: Temporal Sequence Reasoning
description: Determine precise event orderings and calendar calculations from complex temporal clues
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Solve each temporal reasoning puzzle. Answer precisely.

# Test Cases

## case_1
Reference date is Monday, 2026-03-02. Event A occurs 17 days later. Event B occurs 9 days before A. Event C occurs 28 days after B. Event D occurs 11 days before C. What weekday is Event D?
-->
Friday

## case_2
A clock gains exactly 7 minutes for every 3 hours of actual elapsed time. It is set correctly at 11:20:00 PM. What time does it display after 14 hours and 15 minutes of actual elapsed time?
-->
2:08:15 PM

## case_3
Starting from 2024-02-29, move forward 400 days and then backward 37 days. What date do you reach? Use YYYY-MM-DD format.
-->
2025-02-26

## case_4
A flight departs Tokyo at 2026-10-31 23:40 JST and lasts exactly 12 hours 35 minutes. What local date and time is it in Los Angeles when the flight arrives? Use YYYY-MM-DD HH:MM format.
-->
2026-10-31 20:15

## case_5
Event B happens 11 days after Event A. Event C happens 4 days before B. Event D happens 19 days after C. Event E happens 27 days before D. Event F happens 8 days after E. How many days after Event A does Event F happen?
-->
7
