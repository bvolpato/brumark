---
name: Dependency Critical Paths
description: Compute minimum project completion time in dependency DAGs
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Tasks take the stated integer number of hours. Unlimited tasks can run in parallel, but a task may start only after all dependencies finish. All tasks must complete. Output the minimum total completion time in hours.

# Test Cases

## case_1
Durations: A=4, B=3, C=5, D=2, E=4. Dependencies: C after A; D after A and B; E after C and D.
-->
13

## case_2
Durations: P=2, Q=7, R=3, S=4, T=2. Dependencies: R after P; S after P and Q; T after R and S.
-->
13

## case_3
Durations: A=6, B=2, C=4, D=5, E=3, F=1. Dependencies: C after A; D after A and B; E after B; F after C, D, and E.
-->
12

## case_4
Durations: J=3, K=8, L=2, M=6, N=5. Dependencies: L after J; M after J and K; N after L and M.
-->
19

## case_5
Durations: U=5, V=4, W=6, X=2, Y=7, Z=3. Dependencies: W after U; X after U and V; Y after W; Z after X and Y.
-->
21
