---
name: Staff CI Build and Release Review
description: Diagnose hermeticity, caching, flakiness, artifact, and rollout failures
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
A compiled-object cache key includes source hashes and flags, but not compiler version. Workers run two compiler versions. What is the primary defect?

A. Cache entries are too small
B. The cache key is incomplete
C. Source hashes are unnecessary
D. Parallelism is too low
-->
B

## case_2
A test passes in UTC but fails near midnight on developer laptops because it calls the real clock and local timezone. What property is missing?

A. Code coverage
B. Network isolation
C. Deterministic clock and timezone control
D. Snapshot testing
-->
C

## case_3
Staging and production each rebuild source independently from the same tag. A dependency registry changes between builds. What release practice prevents drift?

A. Promote the same immutable artifact through environments
B. Retry the production build
C. Pin only the application repository
D. Build production first
-->
A

## case_4
A flaky test is retried three times and the job is marked green if any attempt passes. What is the main reporting defect?

A. Retries are always forbidden
B. The test should run only locally
C. Passing retries prove correctness
D. The first failure is hidden instead of preserving flaky status
-->
D

## case_5
New code writes a schema shape that old code cannot read during a rolling deploy. Which release pattern is required?

A. Blue-green DNS only
B. Expand-contract compatibility across mixed versions
C. A larger deployment batch
D. Rebuilding dependencies
-->
B

## case_6
A generated client depends on `schema.idl`, but the build rule declares only the generator script as an input. Why can remote caching return stale output?

A. The generator is too fast
B. The output path is relative
C. The build graph omits a real dependency
D. Remote caches cannot store generated files
-->
C

## case_7
A release manifest references image tag `stable`, which is overwritten for each build. What should the manifest reference?

A. An immutable content digest
B. The latest branch name
C. A local filesystem path
D. The deployment timestamp only
-->
A

## case_8
A canary is rolled back when one of its first two requests fails, despite a 0.1% baseline error rate. What guard is most directly missing?

A. More log retention
B. A lower timeout
C. Random canary selection
D. A minimum sample size with an uncertainty-aware threshold
-->
D

## case_9
Build tasks have durations and dependencies:

- A: 4 minutes
- B: 6 minutes
- C: 5 minutes after A
- D: 3 minutes after A and B
- E: 2 minutes after C and D

With unlimited workers, when can E finish?

A. 9 minutes
B. 10 minutes
C. 11 minutes
D. 14 minutes
-->
C

## case_10
Generated client G depends on schema S and generator V. Package P depends on G and runtime R. Test T depends on P. Only S changes. Which artifacts must be invalidated?

A. G only
B. G and P
C. G, P, and T
D. S, V, R, G, P, and T
-->
C

## case_11
A rollout has 480 hosts. Each batch may contain at most 7% of all hosts, rounded down, and every tenth batch is a validation-only pause with no hosts. How many host-carrying batches are required?

A. 14
B. 15
C. 16
D. 17
-->
B

## case_12
A flaky test independently fails each attempt with probability 10%. CI retries twice after the first attempt and marks green if any attempt passes. What green rate is observed?

A. 90%
B. 99%
C. 99.9%
D. 99.99%
-->
C

## case_13
A release builds every combination of 3 operating systems, 2 architectures, and debug/release mode. How many artifacts are produced?

A. 7
B. 10
C. 12
D. 14
-->
C

## case_14
Artifact A is built from commit 12 and schema 7. Artifact B is built from commit 12 and schema 8. Staging tests A, but production deploys B. What exact provenance invariant was violated?

A. Production used fewer workers
B. The tested artifact was not the promoted artifact
C. Schema 8 must be invalid
D. Commit 12 was not immutable
-->
B
