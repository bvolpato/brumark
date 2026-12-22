---
name: Multi-Table Relational Reasoning
description: Track relationships across multiple interrelated tables or datasets
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Given the data, answer the question. Track all relationships carefully.

# Test Cases

## join_logic
Table People: (id=1,name=Alice,dept_id=10), (id=2,name=Bob,dept_id=20), (id=3,name=Charlie,dept_id=10), (id=4,name=Diana,dept_id=30), (id=5,name=Evan,dept_id=20), (id=6,name=Farah,dept_id=40).
Table Projects: (id=100,lead_id=1,dept_id=10), (id=101,lead_id=2,dept_id=30), (id=102,lead_id=1,dept_id=30), (id=103,lead_id=3,dept_id=20), (id=104,lead_id=2,dept_id=20), (id=105,lead_id=4,dept_id=10), (id=106,lead_id=1,dept_id=40), (id=107,lead_id=5,dept_id=20), (id=108,lead_id=6,dept_id=30).
For each person who leads at least one project owned by a department they do not belong to, report the number of such projects. List people alphabetically using `Name=count`.
-->
Alice=2, Bob=1, Charlie=1, Diana=1, Farah=1

## transitive_closure
Friendships: Alice-Bob, Alice-Diana, Bob-Charlie, Bob-Eve, Charlie-Frank, Diana-Eve, Eve-Grace, Frank-Grace, Frank-Ivan, Grace-Helen, Helen-Ivan.
If Charlie is unavailable and cannot be used in a path, what is the minimum number of friendship hops from Alice to Ivan?
-->
5

## dependency_chain
Module A depends on B and C. Module B depends on D and E. Module C depends on E and F. Module D depends on G. Module E depends on G and H. Module F depends on H. Module G depends on nothing. Module H depends on I. Module I depends on nothing.
List all dependencies of module A (direct and transitive) in alphabetical order.
-->
B, C, D, E, F, G, H, I

## rank_calculation
Students and their scores across 4 tests:
Alice: 88, 91, 76, 95
Bob: 94, 83, 89, 87
Charlie: 82, 97, 90, 86
Diana: 91, 85, 93, 92
Evan: 96, 78, 94, 89
Each student's lowest score is dropped. Who has the highest average across the remaining three scores?
-->
Evan

## scheduling_conflict
Room bookings use half-open intervals: Room A: 09:00-10:30, 13:00-14:00. Room B: 10:00-11:00, 12:30-14:30. Room C: 09:30-11:30, 14:00-15:00.
A new 90-minute meeting must start on a half-hour boundary no earlier than 09:00 and end no later than 16:00. How many valid `(room, start-time)` choices exist, and which room has the most valid choices? Use format `total; Room X=count`.
-->
10; Room A=5
