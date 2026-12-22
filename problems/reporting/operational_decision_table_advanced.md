---
name: Staff Operational Decision Table
description: Derive a strict multi-signal rollout decision table from synthetic service metrics
type: qa
weight: 10
metadata:
  synthetic: true
  scoring: markdown_table
---

# Problem

Create a Markdown table with columns `Service`, `Error Delta`, `Latency Delta`, `Throughput Delta`, `Status`, and `Action`.

Rules:

- `rollback` if error delta is greater than 0.8 percentage points, latency increases by more than 20%, or throughput decreases by more than 15%.
- `watch` if any metric regresses but no rollback rule matches.
- `healthy` otherwise.
- Action is `revert`, `monitor`, or `continue` for rollback, watch, or healthy.
- Sort by status in order rollback, watch, healthy, then service alphabetically.
- Error delta: explicit sign, one decimal place, ` pp`.
- Latency and throughput delta: explicit sign, one decimal place, `%`.

Input:

| Service | Error Before | Error After | p95 Before | p95 After | RPS Before | RPS After |
|---|---:|---:|---:|---:|---:|---:|
| alpha | 0.2% | 0.5% | 200 ms | 260 ms | 1000 | 1020 |
| beta | 1.0% | 1.9% | 400 ms | 420 ms | 800 | 810 |
| gamma | 0.5% | 0.6% | 300 ms | 315 ms | 1000 | 900 |
| delta | 0.8% | 0.6% | 500 ms | 450 ms | 500 | 520 |
| epsilon | 0.1% | 0.2% | 100 ms | 100 ms | 200 | 160 |
| zeta | 0.3% | 0.3% | 200 ms | 210 ms | 700 | 700 |

# Solution

| Service | Error Delta | Latency Delta | Throughput Delta | Status | Action |
|---|---:|---:|---:|---|---|
| alpha | +0.3 pp | +30.0% | +2.0% | rollback | revert |
| beta | +0.9 pp | +5.0% | +1.3% | rollback | revert |
| epsilon | +0.1 pp | +0.0% | -20.0% | rollback | revert |
| gamma | +0.1 pp | +5.0% | -10.0% | watch | monitor |
| zeta | +0.0 pp | +5.0% | +0.0% | watch | monitor |
| delta | -0.2 pp | -10.0% | +4.0% | healthy | continue |
