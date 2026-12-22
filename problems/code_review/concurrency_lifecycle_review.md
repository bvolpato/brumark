---
name: Concurrency and Lifecycle Review
description: Identify concurrency and resource-lifecycle defects in short synthetic code scenarios
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Identify the primary defect. Output only the shortest precise answer.

# Test Cases

## case_1
An async function starts four child tasks. When the first task raises, the function returns immediately without cancelling or awaiting the other three. What defect can result?
-->
leaked background tasks
orphaned tasks
orphaned task leak
task leak
Orphaned/leaked tasks
orphaned/leaked tasks
orphan tasks / leaked tasks
Unawaited (leaked) child tasks
Orphaned/leaked tasks (dangling background tasks)
Orphaned/leaked tasks (no structured concurrency)
Orphaned/leaked tasks (structured concurrency violation)

## case_2
Thread A acquires `cache_lock` then `db_lock`. Thread B acquires `db_lock` then `cache_lock`. What defect is possible?
-->
deadlock

## case_3
Two workers execute `if key not in cache: cache[key] = build()` concurrently without synchronization. What defect is this?
-->
race condition
check-then-act race
TOCTOU race
TOCTOU race / duplicate work
TOCTOU race / double-checked race

## case_4
An async worker catches the runtime's cancellation exception, logs it, and continues its loop. What lifecycle problem can result?
-->
shutdown delay
ignored cancellation
swallowed cancellation
zombie task
failure to terminate
cancellation leak
un-cancellable worker
suppressed cancellation
cancellation ignored / unstoppable task

## case_5
A producer sends on an unbuffered channel after its only receiver has exited. The producer has no cancellation path. What defect can result?
-->
goroutine leak
blocked goroutine
blocked producer leak
blocked send
send deadlock
send deadlock / hang
Producer blocks forever (deadlock/hang)
Goroutine/task leak — producer blocks forever on the send (deadlock)

## case_6
Each retry allocates a timer, but failed attempts neither stop nor drain it before creating the next timer. What resource defect is this?
-->
timer leak
Resource leak
Timer/resource leak
Timer/resource leak (unreleased timers accumulate)
