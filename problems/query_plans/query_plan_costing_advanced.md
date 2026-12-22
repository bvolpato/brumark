---
name: Staff Query Plan Cost Reasoning
description: Calculate estimate errors, skew, pruning, transfer, and blocking from synthetic plans
type: qa
weight: 20
metadata:
  synthetic: true
---

# Problem

Calculate or identify the requested plan property. Output only the answer.

# Test Cases

## case_1
A join estimates 500 output rows and produces 250,000. By what factor was cardinality underestimated?
-->
500x
500

## case_2
An inner index scan reports `rows=3 loops=80,000`. How many rows did that node produce across all loops?
-->
240000
240,000

## case_3
A partitioned table has 365 daily partitions. A seven-day predicate scans exactly seven. What percentage of partitions were pruned, rounded to one decimal place?
-->
98.1%

## case_4
A 20 MB dimension is broadcast to 40 workers. How much aggregate network transfer does the broadcast require?
-->
800 MB
800

## case_5
Partial aggregation receives 100,000,000 rows and emits 99,000,000 rows before exchange. Is it materially reducing network volume?
-->
no

## case_6
A hash build needs 12 GB. Each spill partition may use at most 3 GB. What minimum number of equal partitions is required?
-->
4

## case_7
One join key owns 55% of rows across 20 evenly provisioned workers. Relative to the ideal 5% average share, what is the hot worker's load multiple?
-->
11x
11

## case_8
A stage is blocked for 9 minutes out of 10 minutes scheduled. What percentage of scheduled time is blocked?
-->
90%

## case_9
A nested-loop inner node reports `rows=7 loops=125,000`. How many rows does the node produce in total?
-->
875000
875,000

## case_10
A 48 MB build side is broadcast to 75 workers. What aggregate transfer is required in GB using 1,000 MB per GB?
-->
3.6 GB
3.6

## case_11
A query scans 11 of 730 equal partitions. What percentage of partitions are pruned, rounded to two decimal places?
-->
98.49%

## case_12
One key owns 42% of rows across 24 workers. Relative to the ideal average share, what is the hot worker load multiple?
-->
10.08x
10.08

## case_13
A hash build is 27 GB. Each in-memory partition may hold 4 GB. What minimum number of equal spill partitions is required?
-->
7

## case_14
A stage has 24 seconds CPU, 336 seconds blocked, and 360 seconds scheduled. What blocked percentage of scheduled time is this, rounded to one decimal place?
-->
93.3%
