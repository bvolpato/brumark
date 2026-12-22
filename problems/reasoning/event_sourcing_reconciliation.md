---
name: Event Sourcing Reconciliation
description: Reconcile ledger events with duplicate suppression and reversals
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Process each ledger in listed order. Each event has an event id. Ignore an event if its id was already seen. `credit(id, amount)` adds amount; `debit(id, amount)` subtracts amount. `reverse(id, target)` negates a previously applied credit or debit exactly once; ignore it if the target is missing or was already reversed. A reverse event cannot itself be reversed. Output final balance only.

# Test Cases

## case_1
Starting balance: 100. Events: debit(a, 30), credit(b, 12), reverse(c, a), debit(a, 30).
-->
112

## case_2
Starting balance: 75. Events: credit(p, 40), debit(q, 18), reverse(r, p), reverse(s, p), credit(t, 9).
-->
66

## case_3
Starting balance: 0. Events: reverse(x, missing), debit(d, 55), credit(c, 20), reverse(z, d).
-->
20

## case_4
Starting balance: 210. Events: debit(m, 35), debit(n, 80), reverse(r, n), credit(k, 7), reverse(u, m).
-->
217

## case_5
Starting balance: 50. Events: credit(a, 100), debit(b, 65), credit(c, 13), reverse(d, c), reverse(e, b), debit(f, 22).
-->
128
