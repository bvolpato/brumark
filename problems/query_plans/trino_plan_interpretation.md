---
name: Distributed SQL Query Plan Interpretation
description: Diagnose performance and correctness signals in synthetic distributed SQL plans
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Interpret each synthetic query-plan excerpt. Output the shortest technically precise answer.

# Test Cases

## case_1
```
Filter[tenant_id = 42 AND event_date >= DATE '2026-06-01']
  Input: 120,000,000 rows
  Output: 42,000 rows
  TableScan[events]
    Constraint: ALL
```
What is the main optimization failure?
-->
filter not pushed down
predicate pushdown failure
no predicate pushdown
predicate pushdown/partition pruning failed
Predicate pushdown failed
Missing predicate pushdown
missing predicate pushdown
predicate pushdown missing
Missing predicate pushdown.
predicate not pushed into scan
predicate pushdown not applied
predicate not pushed into TableScan
Missing predicate pushdown; full table scan
Predicate pushdown not applied to TableScan
Missing predicate pushdown/partition pruning
Predicate pushdown / partition pruning failure
Predicate not pushed down (no partition/index pruning)
Filter applied after full TableScan instead of pushdown
Predicate pushdown missing; filter not pushed to TableScan
Predicate pushdown not applied (filter was not pushed to the scan)
Predicate pushdown/filter not applied (filter evaluated after scan)
Missing predicate pushdown/partition pruning into TableScan (Constraint: ALL)

## case_2
```
TableScan[events]
  Constraint: event_date >= DATE '2026-06-01' AND tenant_id = 42
  Input: 42,000 rows
  Output: 42,000 rows
```
What optimization is working?
-->
predicate pushed down
predicate pushdown

## case_3
```
Aggregate(FINAL)[region, sum(revenue)]
  RemoteSource
    Aggregate(PARTIAL)[region, sum(revenue)]
      TableScan[orders]
```
What reduces rows before the network exchange?
-->
partial aggregation
partial pre-aggregation
Partial (local) aggregation
Partial (pre-)aggregation before the exchange
Partial (pre-)aggregation on each worker before the exchange
Partial (local) pre-aggregation on each worker before the network exchange
Partial (pre-)aggregation on each worker before the exchange, so only per-worker partial sums per region are shipped

## case_4
```
Join[REPARTITION, orders.region_id = regions.id]
  orders: 8.4 GB
  regions: 12 MB
```
What plan change would usually reduce network transfer?
-->
broadcast regions
broadcast the regions table
broadcast the regions side
Broadcast join
Broadcast join (regions)
broadcast the small side
broadcast the small table
Broadcast the 12 MB regions table
Broadcast the small regions table
Broadcast the 12 MB regions table.
Broadcast/replicated join of regions
broadcast the smaller 'regions' table
Use a broadcast join of the small regions table
Broadcast the small regions table (use broadcast join)
Broadcast small regions table instead of repartitioning
Broadcasting the small regions table (use broadcast join)
Broadcast join of the small regions table instead of repartitioning
Broadcast the 12 MB regions table instead of repartitioning both sides
Broadcast the small regions table instead of repartitioning both sides
Broadcast the small regions table (12 MB) instead of repartitioning both sides
Broadcast the small regions table instead of repartitioning the large orders table
Broadcast the small regions table (broadcast hash join) instead of repartitioning/shuffling the 8.4 GB orders table

## case_5
```
HashBuild[customers]
  Estimated rows: 800
  Actual rows: 2,600,000
Join distribution: BROADCAST
Failure: worker out of memory
```
What planner issue most directly explains the unsafe join choice?
-->
cardinality underestimation
underestimated cardinality
Bad cardinality estimate
bad cardinality estimate
Row count underestimation
stale/underestimated stats
Incorrect cardinality estimation
stale/wrong cardinality estimate
Underestimated build-side cardinality
Severe build-side cardinality underestimate
Severely underestimated customer cardinality
Severely underestimated customers cardinality
Severely underestimated build-side cardinality
Cardinality (row estimate) misestimation of the build side
Bad cardinality estimate (customers severely underestimated)
Inaccurate/outdated statistics underestimating build side rows
Cardinality misestimate (stale/missing statistics) for the build side
Inaccurate cardinality estimation (underestimate) leading to broadcast join
Severe cardinality misestimation (800 vs 2.6M rows) led to unsafe broadcast join choice
Inaccurate statistics underestimated the build side (800 vs 2,600,000), causing a broadcast join
Cardinality misestimation (800 est. vs 2.6M actual) leading to unsafe broadcast of the build side
Severe cardinality misestimate (800 estimated vs 2.6M actual) from stale/missing statistics, causing an unsafe broadcast build side

## case_6
```
Join
  dynamicFilterAssignments = {df_12 -> orders.customer_id}
  Scan[orders]
  Scan[customers]
    dynamicFilters = {customer_id = df_12}
```
What optimization is present?
-->
dynamic filtering
Dynamic filter
Dynamic filter pushdown
Dynamic filter pushdown from the join to the orders scan
Dynamic filter / runtime filter pushdown from join build side to probe side scan
Dynamic (runtime) filtering: join-derived filter df_12 pushed down to the orders scan

## case_7
```
TopNFinal[100 by score DESC]
  RemoteSource
    TopNPartial[100 by score DESC]
      TableScan[candidates]
```
What optimization limits data sent across workers?
-->
partial TopN
partial top-n
Partial top N

## case_8
```
Stage CPU time: 38s
Stage scheduled time: 10m 04s
Stage blocked time: 9m 11s
Input: 4,200 rows
```
Which timing dimension dominates?
-->
blocked time
Scheduled time (waiting/queuing) dominates
Blocked/waiting time dominates (9m11s of 10m04s scheduled vs 38s CPU)
