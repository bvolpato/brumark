---
name: Benchmark Delta Report
description: Build a precise Markdown comparison table from synthetic benchmark results
type: qa
weight: 5
metadata:
  synthetic: true
  scoring: markdown_table
---

# Problem

Create a Markdown table with columns `Model`, `Baseline`, `Candidate`, `Delta`, and `Graded`.

Requirements:

- Sort by delta descending.
- Show scores with one decimal place and `%`.
- Show delta with an explicit sign, one decimal place, and `pp`.
- Show graded count as `graded/120`.

Input:

| Model | Baseline | Candidate | Graded |
|---|---:|---:|---:|
| Birch | 70 | 68 | 118 |
| Cedar | 61 | 66 | 120 |
| Falcon | 45 | 57 | 120 |

# Solution

| Model | Baseline | Candidate | Delta | Graded |
|---|---:|---:|---:|---:|
| Falcon | 45.0% | 57.0% | +12.0 pp | 120/120 |
| Cedar | 61.0% | 66.0% | +5.0 pp | 120/120 |
| Birch | 70.0% | 68.0% | -2.0 pp | 118/120 |
