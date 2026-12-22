---
name: Complex State Machine Execution
description: Execute multi-register state machines with branching and conditional logic
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Execute the state machine exactly as described and give the final state.

# Test Cases

## two_stack_machine
A machine has two stacks (S1, S2) and a register R. Starting state: S1=[], S2=[], R=0.
Instructions:
1. PUSH S1, 8
2. PUSH S1, 5
3. PUSH S2, 11
4. POP S1 into R
5. PUSH S2, R
6. POP S1 into R
7. ADD R, (POP S2)
8. PUSH S1, R
9. PUSH S2, 4
10. POP S2 into R
11. MULTIPLY R by (POP S1)
12. PUSH S2, R
13. POP S2 into R
14. SUBTRACT 3 from R
What is R?
-->
49

## counter_machine
A machine has two counters: C1=17, C2=5. It runs this loop while C1 > 0: if C1 is divisible by 3, set C2 = C2 + 2*C1; otherwise if C1 is even, set C2 = C2 - C1; otherwise set C2 = C2 + 1. Then set C1 = C1 - 2. What is the final value of C2?
-->
65

## tape_machine
A circular tape contains `ALGORITHM`. Head starts at index 2, direction=RIGHT. Perform exactly 24 actions. At each action: if the current cell contains a vowel, write `X` and reverse direction; otherwise replace the current letter with its next alphabet letter, wrapping Z to A. Then move one cell in the current direction, wrapping around tape ends. What string is on the tape after 24 actions?
-->
YXZZTZYIN

## nested_state
Machine states: START, REDUCE, CHECK, ADJUST, DONE. Variable n=41.
- In START: if n > 20, go to REDUCE; otherwise go to ADJUST.
- In REDUCE: set n = n - 7, then go to CHECK.
- In CHECK: if n is divisible by 5, go to DONE; otherwise if n > 12, go to REDUCE; otherwise go to ADJUST.
- In ADJUST: set n = n + 3, then go to CHECK.
What is n when the machine reaches DONE?
-->
20
