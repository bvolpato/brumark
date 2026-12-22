---
name: Constraint Propagation Puzzles
description: Logic puzzles requiring systematic constraint elimination
type: qa
weight: 1.0
metadata:
  optional_period: true
---

# Problem

Use logical constraint elimination to find the unique solution.

# Test Cases

## houses_simple
Three houses in a row (1,2,3), each a different color (Red, Blue, Green). The Red house is not next to the Blue house. The Green house is house 2. House 1 is not Red. What color is house 1?
-->
Blue

## seating
Four people (A, B, C, D) sit around a square table. A sits across from C. B sits to the left of A. Where does D sit?
-->
To the right of A
Across from B
Right of A
To A's right
To A’s right

## number_placement
Place digits 1-4 exactly once in a 2x2 grid. Top-left is 1, bottom-left is 3, and bottom-right is 2. What is the top-right cell?
-->
4

## logic_elimination
Five athletes (P, Q, R, S, T) finished a race. Clues: P finished before Q but after R. S finished last. T finished immediately before S. What is the finishing order?
-->
R, P, Q, T, S

## scheduling
Three tasks (X: 2hr, Y: 3hr, Z: 1hr) must be scheduled. X must finish before Y starts. Z cannot overlap with X. What is the minimum total time if tasks can run in parallel where allowed?
-->
5
5 hours
5hr
5 hrs
