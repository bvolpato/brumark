---
name: Counting Under Constraints
description: Count objects with multiple overlapping constraints - requires careful enumeration
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Count precisely according to the constraints.

# Test Cases

## anagram_count
How many distinct anagrams of "MISSISSIPPI" have no two P letters adjacent?
-->
28350

## valid_passwords
How many 6-digit strings have a nonzero first digit, exactly two zero digits, and no two adjacent digits equal?
-->
33048

## paths_grid
How many paths are there from (0,0) to (7,6), moving only one unit right or up, that never visit (2,2), (4,3), or (5,5)?
-->
377

## divisibility
How many integers between 1 and 1000 inclusive are divisible by exactly one of 4, 6, and 9?
-->
278

## handshakes
At a conference, 12 people are split into three departments of 4. No two people in the same department shake hands. All cross-department pairs shake hands except for three specified cross-department pairs who decline. How many handshakes occur?
-->
45

## derangements
Seven named employees are assigned to seven desks bearing their names. How many assignments put nobody at their own desk and also do not assign Alice to Bob's desk?
-->
1545

## binary_strings
How many 12-bit binary strings have exactly five 1s, contain no adjacent 1s, and have different first and last bits?
-->
30
