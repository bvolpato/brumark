---
name: Staff Migration Rollout Invariants
description: Select safe online schema, backfill, rollback, and CDC practices
type: qa
weight: 20
metadata:
  synthetic: true
  answer_format: multiple_choice
---

# Problem

For each scenario, choose the best answer. Output only the option letter.

# Test Cases

## case_1
A backfill orders by `(updated_at, id)`. Many rows share `updated_at`, and the job resumes after a crash. What checkpoint is required?

A. `updated_at` only
B. The row count
C. Both `updated_at` and `id`
D. The process start time
-->
C

## case_2
A large table needs a new required column. Old binaries will run during deployment. Which sequence is safest?

A. Add nullable column, deploy compatible writers/readers, backfill, then enforce
B. Add `NOT NULL` and update all rows in one transaction
C. Deploy code that requires the column before adding it
D. Stop all reads for the rollout
-->
A

## case_3
During dual-write migration, the new store is unavailable after the old-store write commits. Returning success would create divergence. What is the key requirement?

A. Ignore the new-store error
B. Define an atomic or recoverable write path with durable reconciliation
C. Reduce log verbosity
D. Read only from the new store immediately
-->
B

## case_4
A migration wants to compare new read behavior without affecting users. Which technique provides evidence with low serving risk?

A. Delete old data early
B. Route all traffic to the new path
C. Disable result comparison
D. Shadow reads with mismatch measurement
-->
D

## case_5
A backfill reads a row, computes a value, and updates it while normal writers may change source fields. How can it avoid overwriting newer state?

A. Update conditionally on the source version it read
B. Use a larger batch
C. Sort by a random key
D. Disable retries
-->
A

## case_6
CDC consumers mirror inserts and updates but ignore deletes. What is required to prevent resurrecting deleted rows downstream?

A. Longer retention only
B. Periodic process restarts
C. Delete tombstones or equivalent deletion events
D. Smaller messages
-->
C

## case_7
Usernames will be normalized to lowercase before a unique constraint is added. What must happen first?

A. Add the constraint and inspect failures later
B. Preflight normalized collisions and resolve them
C. Disable validation
D. Lowercase only new rows
-->
B

## case_8
A new constraint has been added without validation so writes are protected. What is the next online step?

A. Drop the constraint
B. Rewrite application history
C. Disable writes
D. Validate existing rows separately, then mark it validated
-->
D

## case_9
Row starts `source=10, derived=20, version=3`. A backfill reads version 3. A user update changes source to 12 and version to 4. Backfill runs `SET derived=source*2 WHERE version=3`. What final `(source, derived, version)` remains?

A. `(10,20,3)`
B. `(12,20,4)`
C. `(12,24,4)`
D. `(12,24,5)`
-->
B

## case_10
Rows ordered by `(updated_at, id)` are `(5,1), (5,4), (5,9), (6,2)`. Checkpoint is `(5,4)`. Which rows are next?

A. `(5,1), (5,4)`
B. `(5,4), (5,9)`
C. `(5,9), (6,2)`
D. `(6,2)` only
-->
C

## case_11
Old store accepts writes A, B, C. New store is down for B, but a durable reconciliation log records the failed B write. Reconciliation later succeeds. How many logical records should both stores contain?

A. 2
B. 3
C. 4
D. 6
-->
B

## case_12
CDC stream is `insert(k,1)`, `update(k,2)`, `delete(k)`, then a delayed duplicate `update(k,2)` with an earlier source position. Consumer keeps highest source position including tombstones. What is final state?

A. `k=1`
B. `k=2`
C. deleted
D. both value and tombstone
-->
C

## case_13
Shadow reads compare 40,000 requests. There are 120 value mismatches and 80 timeout-only mismatches. What total mismatch rate is observed?

A. 0.3%
B. 0.5%
C. 2%
D. 5%
-->
B

## case_14
A validation scan processes four equal chunks with violation counts `0, 3, 0, 1`. The constraint can be marked valid only with zero total violations. What is required?

A. Mark valid because most chunks passed
B. Ignore the final chunk
C. Resolve four violations and rerun validation
D. Validate only new writes
-->
C
