---
name: Migration and Backfill Safety
description: Identify safe rollout, retry, and compatibility practices in synthetic migrations
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Review each synthetic migration or backfill. Output the shortest precise answer.

# Test Cases

## case_1
```
UPDATE jobs SET model = 'cedar' WHERE model IS NULL;
```
Running this statement twice leaves the same final state. What property does it have?
-->
idempotent
idempotency
Idempotence
idempotence

## case_2
```
UPDATE accounts SET balance = balance + 10;
```
What retry property is missing?
-->
non-idempotent
not idempotent
idempotency
idempotence

## case_3
A rollout adds a nullable column, deploys dual-write code, backfills, switches reads, then enforces `NOT NULL`. What migration pattern is this?
-->
expand-contract
expand and contract
expand-and-contract
expand/contract migration

## case_4
A backfill checkpoints the highest completed primary key as 5000 and processes rows in ascending order. Where should a retry resume?
-->
after 5000
primary keys greater than 5000
5001

## case_5
A migration lowercases usernames before adding a unique index. What must be checked before the index is created?
-->
preflight uniqueness
case-insensitive collisions
case-insensitive duplicates
no duplicate lowercased usernames
lowercased username collisions
duplicate usernames
duplicates
duplicate collisions
lowercase collisions
duplicate lowercase usernames
duplicate lowercased usernames
No duplicate lowercase usernames
uniqueness of lowercased usernames
Username collisions after lowercasing
No duplicate lowercase usernames exist
No case-insensitive username collisions

## case_6
A default timeout changed from 30 to 60, but some rows contain user-selected values. Which rows should the data migration update?
-->
only default rows
rows still using the old default
rows that inherited the old default
only rows known to use the old default (30)
only rows known to use the old default
rows with default values
rows with old default
Rows with default value
rows still at the old default
Only rows still at old default
only rows with the old default
Rows with the old default only
Only rows still at the old default
Only rows known to have inherited the old default
Only rows inheriting the old default, excluding user-selected values

## case_7
A long backfill scans `id > cursor` while new rows are inserted continuously. What boundary makes completion deterministic?
-->
stable high-water mark
fixed high-water mark
a fixed initial max-id high-water mark
snapshot isolation / max id at start
Fixed max ID
initial max id
Initial max(id)
Max ID at start
max id at start
snapshot max id
start max-id cap
start-time max id
A fixed upper bound
fixed upper-bound id
Fixed max id snapshot
fixed max id snapshot
freeze max id at start
A fixed upper bound/high-water mark
a fixed upper bound/high-water mark
fixed upper bound (max ID at start)
A fixed maximum ID captured at the start
A fixed maximum ID captured at backfill start
A fixed maximum id captured at backfill start
a high-water mark or max id captured before the backfill starts
A fixed maximum primary key captured at the start of the backfill
A fixed upper bound: max id (or snapshot timestamp) captured at start
A fixed upper-bound id (max id at scan start), not an ever-moving end
A fixed upper-bound watermark (max id captured at start) so only rows up to that boundary are processed

## case_8
New writers may emit enum value `paused`, but old readers reject unknown enum values. What must happen first?
-->
deploy compatible readers first
upgrade readers first
deploy tolerant readers first
deploy readers that accept `paused` first
upgrade readers to accept `paused` first
update readers
Readers first
Readers upgraded first
Deploy readers that accept paused
deploy readers that accept paused
Readers must accept `paused` first
Upgrade all readers to accept paused
deploy readers that tolerate unknown enums
Deploy readers that tolerate `paused` first
deploy readers that tolerate unknown values
deploy readers accepting `paused` before writers emit it
deploy readers that accept 'paused' before writers emit it
Deploy readers that accept `paused` before writers emit it
Deploy readers that tolerate paused before enabling new writers
Update/deploy readers to accept 'paused' before writers emit it
Deploy readers that tolerate/accept 'paused' before writers emit it
Old readers must be updated to accept `paused` before writers emit it
Deploy readers that tolerate 'paused' first; only then let writers emit it
Deploy updated readers that accept the new enum value before writers emit it
Deploy readers tolerant of unknown enum values first, then enable writers to emit 'paused'
