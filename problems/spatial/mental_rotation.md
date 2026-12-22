---
name: Mental Rotation
description: Visualize and reason about rotations, reflections, and transformations of shapes
type: qa
weight: 2
metadata:
  case_insensitive: true
---

# Problem

Answer each mental rotation and transformation question. Output only the final answer.

# Test Cases

## case_1
Rotate the point (4, -7) 90 degrees counterclockwise around the origin. What are the resulting coordinates?
-->
(7, 4)

## case_2
Reflect the point (-3, 8) across the line y=x. What are the resulting coordinates?
-->
(8, -3)

## case_3
Rotate this grid 90 degrees clockwise. Return rows separated by ` / `: `ABCD / EFGH / IJKL`.
-->
IEA / JFB / KGC / LHD

## case_4
Rotate this grid 180 degrees. Return rows separated by ` / `: `12 / 34 / 56`.
-->
65 / 43 / 21

## case_5
Start at (2, 5). Rotate 90 degrees clockwise around the origin, translate by (-3, 7), then reflect across the y-axis. What are the final coordinates?
-->
(-2, 5)

## case_6
A square has vertices labeled A (top-left), B (top-right), C (bottom-right), and D (bottom-left). After rotating the square 270 degrees clockwise, which vertex is in the top-left position?
-->
B

## case_7
An arrow initially points north. Rotate it 450 degrees clockwise, then reflect it across a vertical mirror line. Which direction does it point?
-->
West

## case_8
Reflect triangle vertices (1, 2), (5, 2), and (3, 6) across the x-axis, then translate every point by (4, -1). List the transformed vertices in the original order.
-->
(5, -3), (9, -3), (7, -7)

## case_9
Reflect this grid left-to-right, then rotate it 90 degrees counterclockwise. Return rows separated by ` / `: `abc / def / ghi`.
-->
adg / beh / cfi

## case_10
Start at (-6, 4). Reflect across the line y=x, rotate 180 degrees around the origin, then translate by (3, -8). What are the final coordinates?
-->
(-1, -2)
