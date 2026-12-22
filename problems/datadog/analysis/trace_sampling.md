---
name: Datadog Analysis - Trace Sampling Estimates
description: Estimate unsampled trace volumes and sampling effects.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
At 10% sampling, 8,500 traces are retained. Estimate original traces.
-->
85000

## case_2
A service emits 240,000 spans and retains 36,000. What sampling percentage is retained?
-->
15%

## case_3
At 25% sampling, 1,200 retained error traces represent how many original error traces?
-->
4800

## case_4
Sampling changes from 20% to 5% with same traffic. Retained trace volume changes by what factor?
-->
0.25x
4x decrease
4× decrease
decreases by a factor of 4
