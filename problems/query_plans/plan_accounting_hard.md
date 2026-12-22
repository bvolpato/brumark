---
name: Staff Hard Query Plan Accounting
description: Find dominant operators, cardinality errors, and repeated spills
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

For each plan:

- operator work is `actual rows/loop * loops * width`;
- cardinality error is the larger of `actual/estimated` and `estimated/actual`;
- total spill is `spill MB/loop * loops`, summed over all nodes.

Choose the node with greatest work and the node with greatest cardinality error.
Break either tie by lower node number. Output
`work=N#;misestimate=N#;spill=<n>MB`.

# Test Cases

## case_1
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 100 | 10 | 1 | 64 | 0 |
| N2 | 1 | 4 | 1 | 32 | 96 |
| N3 | 1 | 1 | 100 | 128 | 96 |
| N4 | 2000 | 200000 | 1 | 32 | 96 |
| N5 | 1 | 1 | 20 | 64 | 0 |
| N6 | 5 | 1 | 1 | 256 | 96 |
-->
work=N4;misestimate=N4;spill=9888MB
## case_2
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 1 | 4 | 5 | 32 | 96 |
| N2 | 2000 | 200000 | 1 | 64 | 0 |
| N3 | 20 | 2 | 5 | 32 | 96 |
| N4 | 2000 | 8000 | 5 | 64 | 0 |
| N5 | 1 | 100 | 100 | 128 | 32 |
| N6 | 100 | 100 | 5 | 256 | 0 |
-->
work=N2;misestimate=N2;spill=4160MB
## case_3
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 20 | 2 | 1 | 16 | 32 |
| N2 | 500 | 50 | 20 | 256 | 0 |
| N3 | 500 | 50000 | 1 | 128 | 96 |
| N4 | 1 | 1 | 5 | 128 | 0 |
| N5 | 1 | 20 | 20 | 256 | 0 |
| N6 | 1 | 1 | 20 | 64 | 0 |
-->
work=N3;misestimate=N3;spill=128MB
## case_4
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 500 | 10 | 1 | 32 | 32 |
| N2 | 2000 | 8000 | 1 | 16 | 0 |
| N3 | 20 | 80 | 1 | 128 | 96 |
| N4 | 2000 | 2000 | 1 | 64 | 8 |
| N5 | 100 | 10 | 1 | 256 | 0 |
| N6 | 20 | 400 | 5 | 16 | 96 |
-->
work=N2;misestimate=N1;spill=616MB
## case_5
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 1 | 1 | 1 | 16 | 0 |
| N2 | 100 | 10 | 100 | 32 | 8 |
| N3 | 5 | 2 | 2 | 256 | 0 |
| N4 | 20 | 80 | 20 | 64 | 32 |
| N5 | 2000 | 40 | 20 | 256 | 8 |
| N6 | 20 | 80 | 1 | 256 | 8 |
-->
work=N5;misestimate=N5;spill=1608MB
## case_6
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 500 | 250 | 20 | 16 | 32 |
| N2 | 100 | 100 | 1 | 64 | 0 |
| N3 | 500 | 10 | 100 | 128 | 32 |
| N4 | 2000 | 2000 | 100 | 128 | 0 |
| N5 | 5 | 5 | 100 | 64 | 32 |
| N6 | 5 | 1 | 1 | 128 | 96 |
-->
work=N4;misestimate=N3;spill=7136MB
## case_7
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 100 | 400 | 5 | 16 | 8 |
| N2 | 20 | 400 | 1 | 16 | 96 |
| N3 | 500 | 10 | 2 | 16 | 0 |
| N4 | 100 | 10000 | 20 | 16 | 32 |
| N5 | 20 | 80 | 1 | 16 | 0 |
| N6 | 100 | 2 | 1 | 64 | 0 |
-->
work=N4;misestimate=N4;spill=776MB
## case_8
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 2000 | 40000 | 20 | 256 | 8 |
| N2 | 100 | 2 | 1 | 128 | 0 |
| N3 | 5 | 100 | 1 | 32 | 32 |
| N4 | 100 | 2 | 1 | 16 | 0 |
| N5 | 20 | 80 | 5 | 32 | 96 |
| N6 | 20 | 20 | 5 | 64 | 0 |
-->
work=N1;misestimate=N2;spill=672MB
## case_9
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 1 | 1 | 1 | 16 | 8 |
| N2 | 20 | 20 | 2 | 256 | 8 |
| N3 | 1 | 1 | 20 | 16 | 0 |
| N4 | 2000 | 8000 | 1 | 128 | 96 |
| N5 | 1 | 100 | 5 | 256 | 0 |
| N6 | 5 | 5 | 2 | 128 | 0 |
-->
work=N4;misestimate=N5;spill=120MB
## case_10
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 1 | 20 | 1 | 16 | 0 |
| N2 | 5 | 2 | 100 | 128 | 0 |
| N3 | 500 | 50000 | 5 | 128 | 8 |
| N4 | 20 | 1 | 1 | 64 | 32 |
| N5 | 500 | 10000 | 20 | 128 | 32 |
| N6 | 500 | 50 | 1 | 16 | 96 |
-->
work=N3;misestimate=N3;spill=808MB
## case_11
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 1 | 1 | 1 | 128 | 0 |
| N2 | 20 | 1 | 2 | 128 | 96 |
| N3 | 500 | 10 | 1 | 128 | 96 |
| N4 | 100 | 10 | 5 | 16 | 32 |
| N5 | 100 | 400 | 1 | 32 | 96 |
| N6 | 5 | 1 | 1 | 128 | 0 |
-->
work=N5;misestimate=N3;spill=544MB
## case_12
| Node | Estimated rows | Actual rows/loop | Loops | Width B | Spill MB/loop |
|---|---:|---:|---:|---:|---:|
| N1 | 2000 | 40000 | 100 | 256 | 32 |
| N2 | 100 | 10000 | 100 | 32 | 0 |
| N3 | 1 | 1 | 5 | 256 | 8 |
| N4 | 5 | 1 | 100 | 32 | 96 |
| N5 | 20 | 1 | 100 | 64 | 8 |
| N6 | 100 | 50 | 1 | 32 | 0 |
-->
work=N1;misestimate=N2;spill=13640MB
