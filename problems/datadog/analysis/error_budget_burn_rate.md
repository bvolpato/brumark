---
name: Datadog Analysis - Error Budget Burn Rate
description: Compute SLO error-budget consumption from request volumes and errors.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
A 99.9% availability SLO receives 2,000,000 requests with 4,000 errors. What multiple of allowed errors was consumed?
-->
2x | 2×

## case_2
A 99.95% availability SLO receives 8,000,000 requests with 2,000 errors. What percentage of error budget was consumed?
-->
50%

## case_3
A 99.9% SLO allows 10,000 errors in its window. If 7,250 errors occurred, how many errors remain in budget?
-->
2750

## case_4
A service consumed 18% of a 30-day error budget in 3 days. What is its burn-rate multiple relative to even consumption?
-->
1.8x | 1.8×
