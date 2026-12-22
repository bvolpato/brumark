---
name: Affine Coordinate Transforms
description: Apply two-dimensional affine mappings exactly
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

For a starting point `(x, y)`, apply the mapping `T(x, y) = (a*x + b*y + e, c*x + d*y + f)` using the listed coefficients. Output the transformed point as `(x, y)`.

# Test Cases

## case_1
Start `(2, -1)`; coefficients `(a,b,c,d,e,f) = (1,2,3,-1,4,-2)`.
-->
(4, 5)

## case_2
Start `(-3, 5)`; coefficients `(a,b,c,d,e,f) = (0,-1,1,0,2,7)`.
-->
(-3, 4)

## case_3
Start `(4, 1)`; coefficients `(a,b,c,d,e,f) = (-1,0,0,1,6,-3)`.
-->
(2, -2)

## case_4
Start `(2, 3)`; coefficients `(a,b,c,d,e,f) = (2,1,-1,1,0,4)`.
-->
(7, 5)

## case_5
Start `(-1, -2)`; coefficients `(a,b,c,d,e,f) = (1,-2,2,1,3,5)`.
-->
(6, 1)
