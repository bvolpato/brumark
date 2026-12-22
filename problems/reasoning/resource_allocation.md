---
name: Resource Allocation Under Constraints
description: Optimize resource allocation with complex interdependent constraints
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Find the optimal allocation given the constraints.

# Test Cases

## knapsack_simple
You have a bag with capacity 24 kg. Items are listed as (weight, value): A(9,24), B(8,22), C(7,19), D(6,17), E(5,13), F(4,11), G(3,8). Each item may be selected at most once. What is the maximum total value?
-->
66

## worker_assignment
Five workers must be assigned distinct tasks A-E. Costs by task A,B,C,D,E are: Worker1=(9,2,7,8,6), Worker2=(6,4,3,7,5), Worker3=(5,8,1,8,3), Worker4=(7,6,9,4,2), Worker5=(8,5,2,6,7). What is the minimum total cost?
-->
17

## bin_packing
Bins hold 15 units each. Items have sizes: 9, 8, 8, 7, 7, 6, 6, 5, 4, 4, 3, 3. What is the minimum number of bins needed?
-->
5

## scheduling_conflict
Meetings use half-open time intervals, so a meeting ending at 10:30 does not overlap one beginning at 10:30. Meetings: M1(09:00-10:30), M2(09:15-11:00), M3(09:45-10:15), M4(10:00-12:00), M5(10:30-11:30), M6(11:00-12:30), M7(11:45-13:00). What is the minimum number of rooms needed?
-->
4

## budget_allocation
Four projects are already funded at their minimums. Allocate exactly $400 of extra budget in eight $50 units. Each project may receive at most four units. Its successive value gains per additional unit are: P1=(8,7,3,1), P2=(9,6,6,2), P3=(5,5,5,5), P4=(11,1,1,1). How much extra budget should each project receive to maximize total gained value? Output exactly in the format `P1=$..., P2=$..., P3=$..., P4=$...`.
-->
P1=$100, P2=$150, P3=$100, P4=$50
