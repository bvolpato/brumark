---
name: Event Stream Aggregation
description: Compute materialized totals after ordered updates and deletes
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Maintain one integer value per key. `upsert(key, value)` replaces any prior value for that key. `delete(key)` removes the key if present. Process events in order and output the sum of values remaining after all events.

# Test Cases

## case_1
`upsert(a,8), upsert(b,5), upsert(a,11), upsert(c,4), delete(b)`
-->
15

## case_2
`upsert(p,20), upsert(q,12), delete(p), upsert(q,17), upsert(r,9)`
-->
26

## case_3
`upsert(x,5), upsert(y,7), upsert(x,3), upsert(z,10), delete(y), upsert(x,9)`
-->
19

## case_4
`upsert(a,100), upsert(b,-20), upsert(c,15), upsert(a,80), upsert(d,5), delete(c)`
-->
65

## case_5
`upsert(m,6), upsert(n,14), delete(m), upsert(m,12), upsert(n,4), upsert(o,9)`
-->
25
