---
name: Datadog Analysis - Metric Cardinality Estimation
description: Estimate custom-metric series cardinality from tag dimensions.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
A metric has 40 services, 3 environments, and 5 regions. Every combination exists. How many series?
-->
600

## case_2
A metric has 120 hosts, 4 cores per host, and 2 environments. Every combination exists. How many series?
-->
960

## case_3
A trace metric has 25 services, 8 endpoints per service, and 6 status codes. Every combination exists. How many series?
-->
1200

## case_4
Removing a 10-value pod tag from a metric with 2,400 series leaves how many series if all other dimensions stay fixed?
-->
240
