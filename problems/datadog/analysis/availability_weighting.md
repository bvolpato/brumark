---
name: Datadog Analysis - Availability Aggregation
description: Compute request-weighted availability and error rates.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
Service A has 9,900 successes and 100 errors. What is availability?
-->
99%
99.00% (9,900/10,000)
99.0% availability (9,900/10,000)

## case_2
Two endpoints have 900/1000 and 9900/10000 successful requests. What is combined availability?
-->
98.18%
{{num:98.18 | tol:0.01}} (%)?

## case_3
A service receives 250,000 requests and has 375 errors. What is error rate?
-->
0.15%

## case_4
Three regions report 10, 20, and 30 errors across 1,000 requests each. What is combined availability?
-->
98%
98.00% (60 errors / 3,000 requests)
98.00% (60 errors/3,000 requests)
98.0% availability (60 errors/3,000 requests)
