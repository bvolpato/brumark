---
name: Datadog Analysis - Log Error Trends
description: Analyze error-log changes and identify operational spikes.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
Error logs rise from 240 per hour to 600 per hour. What is percentage increase?
-->
150%

## case_2
Services have hourly errors api=80, checkout=220, billing=140. Which service is largest contributor?
-->
checkout

## case_3
Baseline error count is 50 per minute. Current count is 125 per minute. What is current-to-baseline multiple?
-->
2.5x

## case_4
Errors by minute are 10, 12, 11, 55, 58. Which minute first exceeds 4x first-three-minute average?
-->
minute 4 | 4th minute | fourth minute
