---
name: Fixed Offset Temporal Boundaries
description: Convert shifted local timestamps across day and year boundaries
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Offsets are fixed numeric UTC offsets; do not apply daylight-saving rules. First add the stated elapsed minutes in local time, then convert the result to UTC. Output in `YYYY-MM-DD HH:MM UTC` format.

# Test Cases

## case_1
At fixed offset `UTC-05:00`, the local time is `2027-03-14 01:45`. What is the UTC timestamp after 50 elapsed minutes?
-->
2027-03-14 07:35 UTC

## case_2
At fixed offset `UTC+09:30`, the local time is `2028-02-29 23:30`. What is the UTC timestamp after 150 elapsed minutes?
-->
2028-02-29 16:30 UTC

## case_3
At fixed offset `UTC-03:00`, the local time is `2026-12-31 23:50`. What is the UTC timestamp after 25 elapsed minutes?
-->
2027-01-01 03:15 UTC

## case_4
At fixed offset `UTC+05:45`, the local time is `2026-06-30 00:15`. What is the UTC timestamp after subtracting 95 elapsed minutes?
-->
2026-06-29 16:55 UTC

## case_5
At fixed offset `UTC+14:00`, the local time is `2026-01-01 00:05`. What is the UTC timestamp after subtracting 20 elapsed minutes?
-->
2025-12-31 09:45 UTC
