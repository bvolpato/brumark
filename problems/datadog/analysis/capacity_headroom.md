---
name: Datadog Analysis - Capacity Headroom
description: Compute operational headroom and required replica counts.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
A cluster has 96 vCPUs and current load is 72 vCPUs. What percentage headroom remains?
-->
25%

## case_2
A service receives 4,500 requests per second. One replica safely handles 600 requests per second. Minimum replicas required?
-->
8

## case_3
A deployment has 12 replicas using 65% CPU each on average. At same load, how many replicas are needed to target at most 50% average CPU? Round up.
-->
16

## case_4
Storage is 7.2 TB of a 9 TB limit. What percentage capacity remains?
-->
20%
