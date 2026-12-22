---
name: Adversarial Logic Traps
description: Logic puzzles that exploit common cognitive biases and trick naive pattern matching
type: qa
weight: 1.0
metadata:
  optional_period: true
---

# Problem

Answer each logic puzzle precisely. Watch out for traps—these are designed to exploit shortcuts.

# Test Cases

## case_1
A bat and a ball cost $1.10 in total. The bat costs $1.00 more than the ball. How much does the ball cost in cents?
-->
5

## case_2
If it takes 5 machines 5 minutes to make 5 widgets, how many minutes would it take 100 machines to make 100 widgets?
-->
5

## case_3
In a lake, there is a patch of lily pads. Every day, the patch doubles in size. If it takes 48 days for the patch to cover the entire lake, how many days would it take for the patch to cover half of the lake?
-->
47

## case_4
A farmer has 15 sheep. All but 8 die. How many sheep does the farmer have left?
-->
8

## case_5
You have a 3-gallon jug and a 5-gallon jug. How do you measure exactly 4 gallons of water? How many total pour/fill/empty operations does it take at minimum?
-->
6
6 operations
6 ops
6: fill 5, pour 5→3, empty 3, pour 5→3, fill 5, pour 5→3 (4 gallons remain in the 5-gallon jug)
6: fill 5, pour into 3, empty 3, pour 5 into 3, fill 5, pour 5 into 3 (leaves 4 in the 5-gallon jug)

## case_6
Three people check into a hotel room that costs $30. They each pay $10. Later, the manager realizes the room only costs $25 and gives $5 to the bellboy to return. The bellboy keeps $2 and gives $1 back to each person. Now each person paid $9, totaling $27. The bellboy has $2. That's $29. Where is the missing dollar?
-->
There is no missing dollar
No dollar is missing
No missing dollar
nowhere
The $27 already includes the bellboy's $2
$27 = $25 + $2; plus $3 returned = $30
# metadata: {"semantic_equivalence": true, "accepted_answers": ["None", "None: $27 = $25 + $2; plus $3 returned = $30", "None. The $27 includes the $25 room charge and the bellboy's $2; the other $3 was returned.", "No dollar is missing: the $27 includes the $25 room charge and the bellboy's $2.", "No dollar is missing; the $27 already includes the bellboy's $2.", "No dollar is missing: $27 = $25 room + $2 kept; $3 was returned.", "No dollar is missing: $27 includes the $25 room and the $2 kept; $3 was returned."]}

## case_7
I have two coins that total 30 cents. One of them is not a nickel. What are the two coins?
-->
A quarter and a nickel
25 cents and 5 cents
