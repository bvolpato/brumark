---
name: Datadog Analysis - Metric Rate and Rollup Math
description: Compute rates and rollups from telemetry counters.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
A counter rises from 12,000 to 15,600 over 60 seconds. What is average per-second rate?
-->
60

## case_2
Five one-minute error counts are 12, 18, 10, 20, 15. What is five-minute sum rollup?
-->
75

## case_3
Five CPU samples are 20, 30, 40, 50, 60 percent. What is average rollup?
-->
40%

## case_4
A byte counter rises by 9,000,000 over 300 seconds. What is bytes-per-second rate?
-->
30000
