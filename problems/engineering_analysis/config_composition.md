---
name: Configuration Composition
description: Resolve layered synthetic configuration with explicit precedence and merge rules
type: qa
weight: 8
metadata:
  synthetic: true
---

# Problem

Use these rules:

- Mapping keys merge recursively.
- Later values override earlier values.
- Lists replace rather than append.
- A key prefixed with `~` deletes that key.
- Runtime precedence is CLI > environment > file > default.

Output only the requested effective value.

# Test Cases

## case_1
Base: `{timeout: 60, retry: {count: 2, backoff: 5}}`

Child: `{retry: {count: 4}}`

What is effective `timeout`?
-->
60

## case_2
Base: `{checks: [lint, unit]}`

Child: `{checks: [sql]}`

What is the only effective check?
-->
sql

## case_3
Base: `{runner: {judge: J1, workers: 4}}`

Child: `{runner: {~judge: null}}`

What is the effective state of `runner.judge`?
-->
absent
deleted

## case_4
Default workers: `2`

File workers: `4`

Environment workers: `8`

No CLI override.

What is effective workers?
-->
8

## case_5
Default timeout: `30`

File timeout: `60`

Environment timeout: `45`

CLI timeout: `90`

What is effective timeout?
-->
90

## case_6
Chart default: `replicas: 2`

Values file: `replicas: 4`

CLI: `--set replicas=6`

What is effective replicas?
-->
6

## case_7
Composition order:

1. base: `{batch: 1}`
2. task: `{batch: 2}`
3. local `_self_`: `{batch: 4}`

What is effective batch size?
-->
4

## case_8
Base: `{cache: {enabled: true, ttl: 60}}`

Child: `{cache: {ttl: 300}}`

What are effective `enabled` and `ttl`, in that order?
-->
true, 300
true and 300
