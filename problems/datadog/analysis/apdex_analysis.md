---
name: Datadog Analysis - Apdex Calculation
description: Compute Apdex from satisfied, tolerating, and frustrated requests.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
Out of 1,000 requests, 700 are satisfied and 200 tolerating. Using Apdex=(satisfied+tolerating/2)/total, what is Apdex?
-->
0.8

## case_2
Out of 800 requests, 600 are satisfied and 120 tolerating. What is Apdex?
-->
0.825

## case_3
Out of 2,000 requests, 1,500 are satisfied and 300 tolerating. What is Apdex?
-->
0.825

## case_4
Out of 500 requests, 450 are satisfied and 40 tolerating. What is Apdex?
-->
0.94
