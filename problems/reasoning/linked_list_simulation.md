---
name: Linked List Mental Simulation
description: Simulate pointer operations on linked lists without code execution
type: qa
weight: 10.0
metadata:
  scoring: linked_list
  optional_period: true
---

# Problem

Simulate the linked list operations by hand and give the final state.

# Test Cases

## reverse_list
Linked list: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> null. Reverse it, delete the node at index 1 (0-indexed), then insert a node with value 9 at index 3. What is the new list?
-->
8 -> 6 -> 5 -> 9 -> 4 -> 3 -> 2 -> 1
8 -> 6 -> 5 -> 9 -> 4 -> 3 -> 2 -> 1 -> null

## delete_middle
Linked list: A -> B -> C -> D -> E -> F -> G -> H -> null. Delete index 5, then delete index 1, then insert X at index 2, then rotate the list right by 2 positions. What is the new list?
-->
G -> H -> A -> C -> X -> D -> E
G->H->A->C->X->D->E->null

## merge_sorted
List 1: 1 -> 3 -> 3 -> 7 -> 10 -> null. List 2: 2 -> 3 -> 5 -> 8 -> 10 -> 11 -> null. Merge them into one sorted list, preserving duplicate values. What is the result?
-->
1 -> 2 -> 3 -> 3 -> 3 -> 5 -> 7 -> 8 -> 10 -> 10 -> 11
1 -> 2 -> 3 -> 3 -> 3 -> 5 -> 7 -> 8 -> 10 -> 10 -> 11 -> null

## cycle_detection
List: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 4 (back to node with value 4). Using Floyd's algorithm with both pointers starting at node 1, move slow one step and fast two steps before each comparison. At which node value do the slow and fast pointers first meet?
-->
7

## swap_pairs
Linked list: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> null. Swap every two adjacent nodes, leaving an unpaired final node in place, then rotate the resulting list right by 3 positions. What is the result?
-->
8 -> 7 -> 9 -> 2 -> 1 -> 4 -> 3 -> 6 -> 5
8 -> 7 -> 9 -> 2 -> 1 -> 4 -> 3 -> 6 -> 5 -> null

## partition
Linked list: 7 -> 2 -> 9 -> 4 -> 1 -> 8 -> 5 -> 3 -> 6 -> null. Partition around value 5 (values < 5 come before values >= 5, preserving original order within each group), then reverse only the >= 5 partition. What is the result?
-->
2 -> 4 -> 1 -> 3 -> 6 -> 5 -> 8 -> 9 -> 7
2 -> 4 -> 1 -> 3 -> 6 -> 5 -> 8 -> 9 -> 7 -> null
