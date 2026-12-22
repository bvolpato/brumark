---
name: Staff Concurrency Failure Modes
description: Diagnose subtle synchronization, cancellation, publication, and lifecycle defects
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
A condition-variable consumer checks `if queue_empty: wait()` and then removes an item. Which change handles spurious wakeups and competing consumers?

A. Replace the check with `while queue_empty: wait()`
B. Sleep after every wakeup
C. Signal before adding an item
D. Remove the mutex
-->
A

## case_2
An async function acquires a process-wide mutex, then awaits a remote request while holding it. Other tasks need the mutex to complete the request's callback. What is the primary risk?

A. Integer overflow
B. Cache pollution
C. Deadlock or severe lock convoying across an await
D. Duplicate log lines
-->
C

## case_3
A task acquires a semaphore, is cancelled before entering the existing `try/finally`, and never releases the permit. What must change?

A. Establish cleanup immediately after acquisition so cancellation releases the permit
B. Increase the semaphore size
C. Ignore cancellation
D. Replace the semaphore with a timer
-->
A

## case_4
A lock-free stack compares only a head pointer. Another thread pops node A, reuses its address, and pushes it again before the compare-and-swap. What is this?

A. Priority inversion
B. False sharing
C. Write skew
D. The ABA problem
-->
D

## case_5
Double-checked lazy initialization publishes a pointer without the language's required memory-ordering guarantee. Another thread can observe a non-null pointer before fields are initialized. What is the defect?

A. Starvation
B. Unsafe publication
C. Dead code
D. Stack overflow
-->
B

## case_6
A producer sends forever on an unbuffered channel. Its only consumer exits on the first error, and no cancellation signal reaches the producer. What can result?

A. A blocked producer leak
B. Guaranteed data loss without blocking
C. Automatic channel closure
D. A database deadlock
-->
A

## case_7
Timer callback generation 8 fires after generation 9 has replaced the timer and mutates current state. What check prevents the stale callback?

A. Compare the callback generation with the current generation
B. Make the timer interval longer
C. Run both callbacks serially without a check
D. Retry generation 8
-->
A

## case_8
Two threads each execute `counter = counter + 1`. Individual loads and stores are atomic, but the read-modify-write sequence is not. What failure is possible?

A. ABA
B. Deadlock
C. Lost update
D. Use-after-free
-->
C

## case_9
Counter starts at 0. Interleaving:

1. T1 reads 0
2. T2 reads 0
3. T1 writes 1
4. T2 writes 1

What is final counter?

A. 0
B. 1
C. 2
D. Undefined because reads are atomic
-->
B

## case_10
A semaphore starts with two permits.

1. A acquires
2. B acquires
3. C blocks
4. A releases
5. C acquires
6. B is cancelled without releasing

How many permits are available?

A. 0
B. 1
C. 2
D. 3
-->
A

## case_11
Queue starts `[x]`. Two consumers execute:

1. C1 checks non-empty
2. C2 checks non-empty
3. C1 removes `x`
4. C2 removes front

Without rechecking under one lock, what can C2 encounter?

A. Guaranteed `x`
B. An empty-queue failure
C. A deadlock with C1
D. A duplicated queue item
-->
B

## case_12
Generation starts at 4. Callback A captures 4. State advances to 5 and callback B captures 5. B applies, then A runs. With a generation equality guard, how many callbacks mutate state?

A. 0
B. 1
C. 2
D. It depends on wall-clock time
-->
B

## case_13
Two transfers lock accounts in source-then-destination order:

- T1 transfers 1 to 2
- T2 transfers 2 to 1

Both acquire their source lock before either requests destination. What happens?

A. Both commit
B. T1 commits first
C. T2 commits first
D. They deadlock
-->
D

## case_14
A once-initializer sets fields `a=1`, `b=2`, then publishes the pointer. Publication has release semantics and readers use acquire semantics. What may an acquiring reader that sees the pointer observe?

A. Only `a=1, b=2`
B. `a=1, b=0`
C. `a=0, b=2`
D. Both partially initialized states
-->
A
