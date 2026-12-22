---
name: Graph Theory Basics
description: Solve graph problems requiring precise counting and path tracking
type: qa
weight: 0.5
metadata:
  optional_period: true
---

# Problem

Solve each graph theory problem. Give only the number or answer requested.

# Test Cases

## case_1
A complete graph K5 (5 vertices, every pair connected). How many edges does it have?
-->
10

## case_2
A tree with 10 vertices has how many edges?
-->
9

## case_3
In a graph with vertices {A,B,C,D} and edges {(A,B), (B,C), (C,D), (D,A), (A,C)}, what is the degree of vertex A?
-->
3

## case_4
A directed graph has 4 vertices and 6 edges. What is the maximum number of edges a directed graph with 4 vertices can have (no self-loops, no parallel edges)?
-->
12

## case_5
Does this graph have an Eulerian circuit? Vertices: {1,2,3,4}, Edges: {(1,2), (2,3), (3,4), (4,1), (1,3), (2,4)}. Answer Yes or No.
-->
No

## case_6
What is the chromatic number of the Petersen graph?
-->
3
