---
name: Datadog Analysis - Latency Percentile Deltas
description: Analyze latency percentile changes during incidents.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
Baseline p95 latency is 240 ms and incident p95 is 420 ms. What is percentage increase?
-->
75%

## case_2
A service p99 falls from 900 ms to 630 ms after rollback. What is percentage decrease?
-->
30%

## case_3
Endpoint A p95 moves 180 to 270 ms; endpoint B moves 500 to 650 ms. Which endpoint has larger percentage regression?
-->
Endpoint A
A

## case_4
p50 is 80 ms and p95 is 320 ms. What is p95-to-p50 ratio?
-->
4x | 4× | 4:1
