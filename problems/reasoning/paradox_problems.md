---
name: Paradoxical Self-Reference
description: Problems with self-referential or paradoxical structures
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Answer each question. Some are genuinely paradoxical — answer based on the most common logical interpretation.

# Test Cases

## liar_paradox_variant
Person A says "B is lying." Person B says "C is telling the truth." Person C says "A is lying." If exactly one of them is telling the truth, who is it?
-->
A

## knights_knaves
On an island, Knights always tell the truth and Knaves always lie. You meet two people. Person A says: "At least one of us is a Knave." What are A and B?
-->
A is a Knight, B is a Knave
A Knight, B Knave

## self_describing
In a self-describing sequence, the first element says how many 0's are in the sequence, the second says how many 1's, and so on. Of the 4-digit self-describing numbers, what is the smaller one?
-->
1210

## birthday_paradox
What is the minimum number of people needed in a room for there to be a greater than 50% chance that at least two share a birthday? (Assume 365 days)
-->
23

## elimination_puzzle
Five people (A, B, C, D, E) are in a room. Rules: If A is present, B must leave. If B leaves, C stays. If C stays, D must leave. If D leaves, E stays. Starting with all present, who remains after all rules are applied?
-->
A, C, E
