---
name: Staff Capacity and Cost Planning
description: Perform multi-step capacity, queue, storage, and cost calculations
type: qa
weight: 20
metadata:
  synthetic: true
---

# Problem

Calculate each result. Output only the requested value.

# Test Cases

## case_1
A service runs 18 replicas at 72% CPU. It should run at no more than 55% CPU after losing any one of three equally sized zones. What minimum total replica count is required?
-->
36

## case_2
A queue has 1,800,000 messages. New messages arrive at 2,000/s. Twenty-five workers each process 120/s. Assuming rates stay constant, how many minutes until the queue drains?
-->
30 minutes
30

## case_3
A system writes 4 TB of logical data per day, retains seven days, compresses by 2.5x, and stores three replicas. How much physical storage is required?
-->
33.6 TB
33.6

## case_4
For six hours, 40 on-demand workers cost $0.80/hour and 60 spot workers cost $0.28/hour. What is total compute cost?
-->
$292.80
292.80

## case_5
A 99.95% SLO receives 40,000,000 requests. It records 12,000 errors. What percentage of its allowed error budget was consumed?
-->
60%

## case_6
One region serves 90% of requests at p95 100 ms. Another serves 10% at p95 900 ms. What is global p95 from only this information?
-->
cannot determine
not enough information
cannot be determined

## case_7
Input processing uses 2 billion tokens. Seventy-five percent are cached. Uncached tokens cost $2.00 per million and cached tokens cost $0.20 per million. What is total cost?
-->
$1300
1300

## case_8
A rollout covers 240 hosts. Policy limits each batch to at most 8% of all hosts. Using the largest allowed whole-host batch, how many batches are required?
-->
13
13 batches (19 hosts each)

## case_9
A service peaks at 14,400 requests/s. Each replica can safely serve 600 requests/s at target utilization. Replicas are evenly spread across four zones and the service must sustain peak after losing one zone. What minimum total replicas are required?
-->
32

## case_10
A system writes 3.6 TB/day, retains 14 days, compresses by 3x, stores two replicas, and reserves 20% headroom on physical usage. How much provisioned storage is required?
-->
40.32 TB
40.32
42 TB
42

## case_11
A queue has 2,400,000 messages. Arrivals are 2,500/s. Thirty workers each process 110/s. How many minutes until drain?
-->
50 minutes
50

## case_12
For eight hours, 24 reserved workers cost $0.42/hour, 30 on-demand workers cost $0.90/hour, and 46 spot workers cost $0.24/hour. What is total cost?
-->
$384.96
384.96

## case_13
A 99.99% SLO handles 250,000,000 requests. It has 18,000 errors in the first half of the window and 4,000 in the second half. What percentage of total error budget is consumed?
-->
88%

## case_14
A fleet has 1,024 hosts. A batch is at most 6% of fleet, rounded down, but policy caps batches at 50 hosts. Using maximum batches, how many are required?
-->
21
21 batches (50 hosts each)
