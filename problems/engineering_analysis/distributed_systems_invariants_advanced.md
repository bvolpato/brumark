---
name: Staff Distributed Systems Invariants
description: Select the mechanism that preserves safety under retries, leases, partitions, and delayed work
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
A lease holder pauses for 40 seconds. Its 30-second lease expires, another node acquires the lease, and the paused node resumes with a buffered write. Which mechanism prevents the stale owner from committing?

A. Shorter heartbeat intervals
B. A fencing token checked by the storage layer
C. Synchronized wall clocks
D. Exponential retry backoff
-->
B

## case_2
An at-least-once queue delivers `charge-order-17` twice. Charging the card and recording completion use different services. Which design gives the strongest practical duplicate protection?

A. A longer queue visibility timeout
B. Retrying only network errors
C. An idempotency key enforced by the payment service, with durable result reuse
D. Committing the queue offset before charging
-->
C

## case_3
Client A acquires distributed lock token `41`, stalls, and loses the lock. Client B acquires token `42`. A later tries to release the lock. What must the release operation do?

A. Delete the lock because A originally created it
B. Wait for B's lease to expire
C. Compare client timestamps
D. Delete only if the stored token still equals `41`
-->
D

## case_4
Entity ID `7` is deleted and recreated. A delayed command created for the old entity arrives after recreation. Which identifier prevents applying it to the new entity?

A. A longer command timeout
B. An incarnation or generation number
C. The entity's display name
D. A retry counter
-->
B

## case_5
A five-node consensus group splits 2-3. Both sides can still reach clients. Which rule preserves single-leader writes?

A. Only the three-node quorum may elect and commit
B. The side with lower latency may commit
C. Both sides may commit with later reconciliation
D. The previous leader may always continue
-->
A

## case_6
Cache invalidations and fills can arrive out of order. Fill version 18 arrives after invalidation version 19. What should the cache do?

A. Accept whichever message arrived last
B. Accept fills but shorten their TTL
C. Apply the fill only if its version is at least the stored version
D. Retry the invalidation asynchronously
-->
C

## case_7
A consumer commits a database side effect, crashes before committing its queue offset, then receives the event again. Which pattern preserves one logical application?

A. Commit the offset before starting the database transaction
B. Record the event ID and side effect atomically in the database
C. Increase the consumer batch size
D. Disable consumer retries
-->
B

## case_8
Two regions concurrently claim the same globally unique username while disconnected. Which design preserves uniqueness without conflict repair?

A. Region-local uniqueness constraints
B. Last-write-wins replication
C. A single consensus-backed authority or deterministically assigned home region
D. Random delays before retrying
-->
C

## case_9
A fenced ledger starts at `epoch=3, balance=100`. An accepted write requires the current epoch and an operation ID not previously accepted. Process:

1. `write(3,a,-20)`
2. `promote(4)`
3. `write(3,b,+50)`
4. `write(4,a,+30)`
5. `write(4,c,-10)`
6. `promote(5)`
7. `write(5,b,+7)`

What is the final balance?

A. 70
B. 72
C. 77
D. 127
-->
C

## case_10
A replicated register has seven voting replicas. Reads contact four replicas and writes require four acknowledgements. Assuming completed writes remain on their acknowledging replicas, what property follows from quorum sizes alone?

A. Every read contacts every replica
B. Every read quorum intersects every completed write quorum
C. Two concurrent writes cannot overlap
D. Network partitions cannot occur
-->
B

## case_11
Version vector X is `[2,1,0]`; version vector Y is `[1,2,0]`. What is their causal relation?

A. X strictly dominates Y
B. Y strictly dominates X
C. They are concurrent
D. They are identical
-->
C

## case_12
Idempotency uniqueness is scoped by `(tenant, key)`. Process charges:

1. `(A, k1, $10)`
2. `(B, k1, $20)`
3. `(A, k1, $10)`
4. `(A, k2, $5)`

Duplicates return the stored result without charging. What are total successful charge operations and amount?

A. 2 operations, $15
B. 2 operations, $30
C. 3 operations, $30
D. 3 operations, $35
-->
D

## case_13
A last-write-wins register orders updates by `(logical_version, region_id)`. Higher tuple wins, including tombstones. Updates for key `x` arrive:

1. `(5, b, value=red)`
2. `(6, a, tombstone)`
3. `(5, z, value=blue)`
4. `(6, b, value=green)`

What is the final state?

A. deleted
B. red
C. blue
D. green
-->
D

## case_14
A worker accepts jobs only when `job.epoch == worker.epoch`; accepted job IDs are deduplicated. It starts `epoch=8, completed=4`. Process:

1. `job(8,p)`
2. `set_epoch(9)`
3. `job(8,q)`
4. `job(9,p)`
5. `job(9,q)`
6. `job(9,r)`

How many completed jobs are recorded at the end?

A. 6
B. 7
C. 8
D. 9
-->
B
