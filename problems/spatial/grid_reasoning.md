---
name: Grid and Spatial Reasoning
description: Spatial reasoning, grid operations, and mental simulation of 2D space
type: qa
weight: 3
metadata:
  case_insensitive: true
---

# Problem

Answer each spatial reasoning question. Output only the final answer.

# Test Cases

## case_1
What is the Manhattan distance between (-4, 13) and (17, -9)?
-->
43

## case_2
How many axis-aligned squares of any size are in a rectangular grid with 7 columns and 5 rows of cells?
-->
85

## case_3
A robot starts at (8, 7) on a wrapping grid with x coordinates 0-10 and y coordinates 0-8. It moves right 6, up 5, left 14, down 11, then right 3. What is its final position? Increasing y means moving up.
-->
(3, 1)

## case_4
Consider this 3x4 grid:
```
1  2  3  4
5  6  7  8
9 10 11 12
```
After rotating 180 degrees, what is the second row?
-->
8 7 6 5

## case_5
Consider this 7x7 grid where "." is open and "#" is blocked:
```
. # . . . . .
. # . # . . .
. # . # . . .
. . . # . # .
. . . . . # .
. . # # . # .
. . . . . . .
```
Starting at the top-left cell, what is the minimum number of up/down/left/right steps needed to reach the bottom-right cell?
-->
12

## case_6
A chess knight starts on d4 of a standard 8x8 board. How many distinct board squares can it reach after exactly two legal knight moves? Count a square if at least one two-move path reaches it.
-->
27

## case_7
You face North. Turn right 270 degrees, left 90 degrees, right 180 degrees, left 270 degrees, then right 90 degrees. Which direction do you face?
-->
South

## case_8
How many axis-aligned rectangles of any size are in a grid with 8 columns and 6 rows of cells?
-->
756

## case_9
A grid has coordinates from (0, 0) through (4, 6). How many cells share an edge or corner with cell (0, 3)?
-->
5

## case_10
A cube starts with top=Red, bottom=Blue, front=Green, back=Yellow, left=White, right=Orange. Roll it forward so the top moves to the front. Then roll it right so the top moves to the right. Then roll it backward so the top moves to the back. What color is now on top?
-->
Red

## case_11
Starting at (0, 0), move only right or down to reach (5, 5). How many paths avoid blocked cells (1, 1), (1, 3), (2, 3), (3, 1), and (4, 3)?
-->
17

## case_12
What is the area of the polygon whose vertices, in order, are (1, 1), (7, 1), (9, 4), (6, 8), (2, 7), and (-1, 4)?
-->
48.5
