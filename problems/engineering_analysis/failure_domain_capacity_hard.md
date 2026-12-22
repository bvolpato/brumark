---
name: Staff Hard Failure-Domain Capacity
description: Size services at target utilization after correlated zone loss
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

Required surviving instances are
`ceil(peak demand / (per-instance capacity * target utilization))`.
After the stated zone loss, compare that requirement with surviving deployed
instances. Output
`required=<n>;survives=<yes|no>;shortfall=<n>`.

# Test Cases

## case_1
Peak demand is 32000 requests/s. One instance sustains 900 requests/s at 100% utilization. Planning target is 65% utilization. Deployment has 3 zones with 7 instances per zone. It must tolerate loss of 2 zone(s).
-->
required=55;survives=no;shortfall=48
## case_2
Peak demand is 39000 requests/s. One instance sustains 1200 requests/s at 100% utilization. Planning target is 70% utilization. Deployment has 4 zones with 5 instances per zone. It must tolerate loss of 2 zone(s).
-->
required=47;survives=no;shortfall=37
## case_3
Peak demand is 36000 requests/s. One instance sustains 700 requests/s at 100% utilization. Planning target is 60% utilization. Deployment has 5 zones with 11 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=86;survives=no;shortfall=42
## case_4
Peak demand is 32500 requests/s. One instance sustains 1200 requests/s at 100% utilization. Planning target is 65% utilization. Deployment has 5 zones with 4 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=42;survives=no;shortfall=26
## case_5
Peak demand is 26500 requests/s. One instance sustains 1200 requests/s at 100% utilization. Planning target is 70% utilization. Deployment has 4 zones with 6 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=32;survives=no;shortfall=14
## case_6
Peak demand is 8000 requests/s. One instance sustains 700 requests/s at 100% utilization. Planning target is 70% utilization. Deployment has 3 zones with 8 instances per zone. It must tolerate loss of 2 zone(s).
-->
required=17;survives=no;shortfall=9
## case_7
Peak demand is 10000 requests/s. One instance sustains 1500 requests/s at 100% utilization. Planning target is 55% utilization. Deployment has 3 zones with 5 instances per zone. It must tolerate loss of 2 zone(s).
-->
required=13;survives=no;shortfall=8
## case_8
Peak demand is 25500 requests/s. One instance sustains 700 requests/s at 100% utilization. Planning target is 65% utilization. Deployment has 4 zones with 6 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=57;survives=no;shortfall=39
## case_9
Peak demand is 30000 requests/s. One instance sustains 1200 requests/s at 100% utilization. Planning target is 55% utilization. Deployment has 4 zones with 4 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=46;survives=no;shortfall=34
## case_10
Peak demand is 20000 requests/s. One instance sustains 1500 requests/s at 100% utilization. Planning target is 70% utilization. Deployment has 4 zones with 5 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=20;survives=no;shortfall=5
## case_11
Peak demand is 30500 requests/s. One instance sustains 1200 requests/s at 100% utilization. Planning target is 70% utilization. Deployment has 3 zones with 6 instances per zone. It must tolerate loss of 1 zone(s).
-->
required=37;survives=no;shortfall=25
## case_12
Peak demand is 31500 requests/s. One instance sustains 1200 requests/s at 100% utilization. Planning target is 70% utilization. Deployment has 4 zones with 8 instances per zone. It must tolerate loss of 2 zone(s).
-->
required=38;survives=no;shortfall=22
