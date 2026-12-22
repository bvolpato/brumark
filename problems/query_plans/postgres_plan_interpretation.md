---
name: PostgreSQL Query Plan Interpretation
description: Diagnose common PostgreSQL execution-plan pathologies from synthetic plans
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Interpret each synthetic `EXPLAIN ANALYZE` excerpt. Output the shortest technically precise answer.

# Test Cases

## case_1
```
Seq Scan on orders
  Actual Rows: 1,240
  Rows Removed by Filter: 9,998,760
  Filter: tenant_id = 42 AND status = 'open'
```
What missing access path is the clearest first fix?
-->
composite index
index on tenant_id and status
index on orders(tenant_id, status)
index on (tenant_id, status)
B-tree index on orders (tenant_id, status).

## case_2
```
Nested Loop
  Actual Rows: 50,000
  -> Seq Scan on accounts  (rows=50,000 loops=1)
  -> Index Scan on events  (rows=1 loops=50,000)
```
What execution pattern should be investigated first?
-->
nested-loop amplification
nested loop amplification
N+1-style repeated inner index probes
50,000 repeated inner index probes
nested loop join cardinality/costing
nested-loop with per-row index lookup; investigate events join/index selectivity and loop scaling
nested loop with 50k loops; consider hash join

## case_3
```
Sort Method: external merge
Disk: 184320kB
```
What happened?
-->
sort spill
sort spilled to disk
Sort exceeded memory and spilled to disk.
Sort exceeded work_mem and spilled to disk as an external merge
Sort exceeded work_mem and spilled to disk (external merge sort)

## case_4
```
Hash Join
  estimated rows=10
  actual rows=1,080,000
```
What maintenance issue is the most likely first suspect?
-->
stale statistics
Stale or missing planner statistics.
Stale or missing planner statistics; run ANALYZE.
Stale/missing statistics — run ANALYZE so the planner stops estimating 10 rows
Stale/missing statistics — run ANALYZE (row estimate off by ~5 orders of magnitude)

## case_5
```
Bitmap Heap Scan on messages
  Heap Blocks: exact=1820 lossy=9742
  Rows Removed by Index Recheck: 2,840,110
```
What degraded this bitmap scan?
-->
lossy bitmap
lossy bitmap pages
insufficient work_mem caused lossy bitmaps
insufficient work_mem made the bitmap lossy
Insufficient bitmap memory caused lossy pages and extensive rechecks.
work_mem too small — bitmap turned lossy, forcing heap rechecks that discarded 2.8M rows
work_mem was too small, so the bitmap became lossy and required heap rechecks that filtered out rows

## case_6
```
Index Scan on items
  actual time=0.020..0.030 rows=1 loops=100000
```
How should total work across all loops be interpreted? State the multiplication rule or give the cumulative rows and node time. Cumulative node time is not wall-clock query duration.
-->
multiply by loops
multiply per-loop cost by loops
per-loop cost x 100,000 loops
per-loop cost
~0.03 ms per loop × 100,000 ≈ 3 s cumulative
per-loop timing; about 3 seconds total
100,000 rows and ~3 seconds cumulative node time
Multiply per-loop values by loops: 1 row × 100,000 = 100,000 cumulative rows; 0.030 ms × 100,000 = 3,000 ms cumulative node time
Multiply per-loop values by loops: rows = 1 × 100,000 = 100,000 cumulative rows; node time ≈ 0.030 ms × 100,000 ≈ 3,000 ms (3 s)

## case_7
```
Seq Scan on users
  Filter: lower(email) = 'a@example.test'
Existing index: users(email)
```
What index form would directly support this predicate?
-->
expression index
index on lower(email)
Index on (lower(email))
index on (lower(email))
An expression/functional index: CREATE INDEX ON users (lower(email))

## case_8
```
Hash
  Buckets: 262144
  Batches: 32
  Memory Usage: 4096kB
  Disk Usage: 780000kB
```
What happened?
-->
hash spill
hash table spilled to disk
hash spilled to disk in 32 batches
hash spilled to disk
The hash table exceeded work_mem and spilled to disk across 32 batches (780 MB disk usage)
