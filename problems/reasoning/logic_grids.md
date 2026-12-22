---
name: Logic Grids
description: Solve constraint-satisfaction puzzles using deduction on grids
type: qa
weight: 4
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Solve logic grid puzzles using deductive reasoning from given clues"
---

# Problem

Solve each logic puzzle using the clues provided. Output only the answer to the question asked.

# Test Cases

## case_1
Three friends — Alice, Bob, and Carol — each have a different pet: cat, dog, fish.
- Alice doesn't have a cat.
- Bob doesn't have a dog or a fish.
- Carol doesn't have a dog.
What pet does each person have?
-->
Alice: dog, Bob: cat, Carol: fish
Alice has the dog, Bob has the cat, Carol has the fish
Alice has dog, Bob has cat, Carol has fish
Alice has a dog, Bob has a cat, Carol has a fish

## case_2
Three runners finished a race. Their names are Tom, Dick, and Harry.
- Tom didn't finish first or last.
- Harry finished before Tom.
In what order did they finish?
-->
Harry, Tom, Dick
1st: Harry, 2nd: Tom, 3rd: Dick

## case_3
Four houses are in a row, painted red, blue, green, and yellow (not necessarily in that order).
- The red house is immediately to the left of the blue house.
- The green house is not next to the red house.
- The yellow house is on the far left.
What order are the houses from left to right?
-->
Yellow, Green, Red, Blue

## case_4
Three coworkers — Jan, Ken, and Lee — have different roles: manager, developer, designer.
- Jan is not the developer.
- Ken is not the manager.
- The manager and Lee went to the same college.
- Lee is not the designer.
Who has which role?
-->
Jan: manager, Ken: designer, Lee: developer
Jan is the manager, Ken is the designer, Lee is the developer
Jan is manager, Ken is designer, Lee is developer

## case_5
Alice, Bob, and Carol each like a different color: red, blue, green.
- Alice doesn't like red or blue.
- Bob doesn't like green.
- Carol likes red.
What color does Bob like?
-->
Blue

## case_6
Three students scored 85, 90, and 95 on a test. Their names are Xia, Yuki, and Zara.
- Xia scored higher than Yuki.
- Zara did not get the highest score.
- Zara scored higher than Yuki.
Who scored 90?
-->
Zara
