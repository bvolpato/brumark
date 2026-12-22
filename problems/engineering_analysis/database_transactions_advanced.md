---
name: Staff Database Transaction Review
description: Choose safe transaction, indexing, pagination, and consistency patterns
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
Two doctors each observe that the other is on call, then both mark themselves off call in separate snapshot-isolation transactions. Different rows are updated, so both commit. What prevents this write skew?

A. Read committed isolation
B. Serializable isolation or an explicit lock covering the invariant
C. A larger connection pool
D. Retrying only deadlocks
-->
B

## case_2
A service commits an order row, then publishes `OrderCreated`. A crash between those operations can lose the event. Which pattern closes the gap?

A. Publish before the transaction
B. Retry publication from application memory
C. Write an outbox row in the order transaction and publish it asynchronously
D. Increase broker retention
-->
C

## case_3
Rows are ordered by `created_at DESC`, but many rows share a timestamp. Which keyset cursor prevents skips and duplicates?

A. `created_at` only
B. `(created_at, id)` using the same total ordering as the query
C. Page number and page size
D. The current row count
-->
B

## case_4
Application code checks whether an email exists, then inserts if absent. Concurrent requests can both pass the check. What is the correctness boundary?

A. A database unique constraint, with conflict handling
B. A longer application timeout
C. A read replica for the check
D. A process-local mutex
-->
A

## case_5
A serializable transaction fails with a serialization error after reading and writing several rows. What should be retried?

A. Only the final statement
B. Only the writes
C. The commit call without rerunning reads
D. The entire transaction from the beginning
-->
D

## case_6
A large table needs a new validated check constraint with minimal blocking. Which rollout is safest?

A. Rewrite the table in one exclusive transaction
B. Validate in application code only
C. Add the constraint without validation, then validate it separately
D. Stop writes while a full copy is created
-->
C

## case_7
Immediately after updating a profile, the same user reads from an asynchronous replica and sees old data. Which targeted guarantee fixes this?

A. Eventual consistency
B. Session stickiness to the primary or a replica caught up past the write position
C. A shorter cache TTL
D. Random replica selection
-->
B

## case_8
Users are soft-deleted with `deleted_at`. Active users must have unique email addresses, while deleted rows may retain duplicates. Which index encodes the invariant?

A. A normal index on `email`
B. A unique index on `(email, deleted_at)`
C. A partial unique index on `email WHERE deleted_at IS NULL`
D. A hash index on `deleted_at`
-->
C

## case_9
An account starts `balance=100, version=4`.

- T1 reads version 4 and plans `+20`.
- T2 updates `-30 WHERE version=4`, succeeds, and increments version.
- T1 updates `+20 WHERE version=4`, fails, rereads, and retries successfully.

What is the final `(balance, version)`?

A. `(70, 5)`
B. `(90, 5)`
C. `(90, 6)`
D. `(120, 6)`
-->
C

## case_10
Rows ordered by `(created_at DESC, id DESC)` are:

`(11,2), (10,9), (10,7), (10,5), (9,12)`.

The previous page ended at cursor `(10,7)`. A two-row keyset page uses tuple `< (10,7)`. Which IDs are returned?

A. `9, 7`
B. `7, 5`
C. `5, 12`
D. `12` only
-->
C

## case_11
History:

- T1 reads `A=1`
- T2 reads `B=1`
- T1 writes `B=0`
- T2 writes `A=0`
- both commit

Invariant requires `A=1 OR B=1`. Which anomaly occurred?

A. Dirty read
B. Write skew
C. Lost update on one row
D. Phantom delete
-->
B

## case_12
An outbox publisher claims rows 1-100. It publishes 1-60, crashes before marking any row sent, then retries all 1-100. The broker deduplicates by outbox row ID. How many distinct messages are visible?

A. 40
B. 60
C. 100
D. 160
-->
C

## case_13
A transaction creates savepoint S, updates rows A and B, rolls back to S, then updates C and commits. Which updates persist from work after S?

A. A and B only
B. C only
C. A, B, and C
D. None
-->
B

## case_14
T1 locks rows in order `account 1`, then `account 2`. T2 locks `account 2`, then requests `account 1`. T1 then requests `account 2`. What wait-for relation exists?

A. T1 waits for T2; T2 waits for T1
B. Only T1 waits
C. Only T2 waits
D. Neither waits
-->
A
