---
name: Rollout Status Report
description: Derive and format a synthetic rollout decision table
type: qa
weight: 5
metadata:
  synthetic: true
  scoring: markdown_table
---

# Problem

Create a Markdown table with columns `Service`, `Error Delta`, `Latency Delta`, `Status`, and `Action`.

Rules:

- `rollback` if error delta is greater than 1.0 pp or latency delta is greater than 20%.
- `watch` if either delta is positive but no rollback rule matches.
- `healthy` otherwise.
- Action is `revert`, `monitor`, or `continue` for rollback, watch, or healthy.
- Sort status in order rollback, watch, healthy; then service alphabetically.
- Show error delta with explicit sign and one decimal place followed by ` pp`.
- Show latency delta with explicit sign and no decimal places followed by `%`.

Input:

| Service | Error Before | Error After | p95 Before | p95 After |
|---|---:|---:|---:|---:|
| search | 0.4% | 1.8% | 200 ms | 210 ms |
| billing | 0.2% | 0.3% | 500 ms | 625 ms |
| profile | 0.5% | 0.6% | 300 ms | 315 ms |
| catalog | 0.8% | 0.6% | 400 ms | 380 ms |

# Solution

| Service | Error Delta | Latency Delta | Status | Action |
|---|---:|---:|---|---|
| billing | +0.1 pp | +25% | rollback | revert |
| search | +1.4 pp | +5% | rollback | revert |
| profile | +0.1 pp | +5% | watch | monitor |
| catalog | -0.2 pp | -5% | healthy | continue |
