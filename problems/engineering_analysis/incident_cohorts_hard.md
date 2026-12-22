---
name: Staff Hard Sampled Incident Cohorts
description: Correct sampled errors before attributing an aggregate regression
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

Request counts are full traffic. Error counts are sampled independently at the
listed rate, so divide observed errors by that rate before aggregating.

Compute aggregate after error rate minus aggregate before error rate in
percentage points. Identify cohort with largest increase in true error count,
breaking ties by lower cohort number. Output
`delta=<signed value to 3 decimals>pp;cohort=C#`.

# Test Cases

## case_1
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 100000 | 130000 | 383 | 480 | 0.25 |
| C2 | 40000 | 50000 | 256 | 262 | 0.5 |
| C3 | 110000 | 60000 | 132 | 74 | 0.25 |
| C4 | 50000 | 140000 | 210 | 294 | 0.25 |
| C5 | 90000 | 50000 | 45 | 1 | 0.5 |
-->
delta=+0.013pp;cohort=C1
## case_2
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 50000 | 120000 | 44 | 190 | 0.25 |
| C2 | 70000 | 100000 | 153 | 117 | 0.5 |
| C3 | 100000 | 40000 | 240 | 290 | 0.5 |
| C4 | 100000 | 90000 | 247 | 366 | 0.25 |
| C5 | 140000 | 140000 | 117 | 209 | 1 |
-->
delta=+0.213pp;cohort=C1
## case_3
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 150000 | 130000 | 202 | 149 | 1 |
| C2 | 40000 | 80000 | 222 | 283 | 0.5 |
| C3 | 140000 | 80000 | 280 | 222 | 1 |
| C4 | 40000 | 100000 | 40 | 196 | 0.25 |
| C5 | 110000 | 70000 | 188 | 274 | 0.25 |
-->
delta=+0.229pp;cohort=C4
## case_4
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 130000 | 60000 | 213 | 294 | 1 |
| C2 | 120000 | 50000 | 374 | 334 | 1 |
| C3 | 140000 | 130000 | 138 | 285 | 1 |
| C4 | 140000 | 110000 | 254 | 219 | 0.25 |
| C5 | 130000 | 110000 | 138 | 147 | 1 |
-->
delta=+0.136pp;cohort=C3
## case_5
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 140000 | 80000 | 252 | 373 | 0.25 |
| C2 | 50000 | 60000 | 42 | 47 | 1 |
| C3 | 110000 | 50000 | 100 | 255 | 1 |
| C4 | 110000 | 160000 | 373 | 306 | 0.5 |
| C5 | 100000 | 150000 | 145 | 88 | 1 |
-->
delta=+0.099pp;cohort=C1
## case_6
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 110000 | 60000 | 145 | 88 | 0.5 |
| C2 | 70000 | 110000 | 290 | 314 | 0.25 |
| C3 | 60000 | 90000 | 87 | 215 | 1 |
| C4 | 140000 | 70000 | 255 | 221 | 0.25 |
| C5 | 120000 | 50000 | 64 | 218 | 1 |
-->
delta=+0.199pp;cohort=C5
## case_7
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 40000 | 110000 | 71 | 57 | 1 |
| C2 | 50000 | 160000 | 71 | 186 | 1 |
| C3 | 90000 | 140000 | 384 | 357 | 1 |
| C4 | 40000 | 80000 | 36 | 1 | 1 |
| C5 | 160000 | 50000 | 400 | 524 | 0.25 |
-->
delta=-0.070pp;cohort=C5
## case_8
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 80000 | 100000 | 187 | 122 | 1 |
| C2 | 70000 | 40000 | 339 | 482 | 1 |
| C3 | 120000 | 120000 | 266 | 395 | 0.25 |
| C4 | 110000 | 120000 | 95 | 253 | 0.25 |
| C5 | 40000 | 150000 | 326 | 466 | 0.25 |
-->
delta=+0.175pp;cohort=C4
## case_9
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 60000 | 140000 | 130 | 98 | 1 |
| C2 | 160000 | 110000 | 82 | 202 | 1 |
| C3 | 140000 | 160000 | 336 | 317 | 1 |
| C4 | 90000 | 60000 | 83 | 22 | 0.25 |
| C5 | 160000 | 70000 | 30 | 118 | 1 |
-->
delta=+0.003pp;cohort=C2
## case_10
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 140000 | 50000 | 260 | 185 | 0.25 |
| C2 | 120000 | 60000 | 227 | 172 | 0.5 |
| C3 | 160000 | 140000 | 123 | 111 | 1 |
| C4 | 90000 | 100000 | 263 | 337 | 1 |
| C5 | 40000 | 110000 | 212 | 253 | 0.25 |
-->
delta=+0.057pp;cohort=C5
## case_11
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 130000 | 90000 | 348 | 299 | 0.5 |
| C2 | 40000 | 120000 | 228 | 387 | 0.5 |
| C3 | 160000 | 110000 | 142 | 102 | 0.25 |
| C4 | 120000 | 80000 | 150 | 265 | 0.25 |
| C5 | 80000 | 70000 | 214 | 247 | 0.25 |
-->
delta=+0.215pp;cohort=C4
## case_12
| Cohort | Requests before | Requests after | Observed errors before | Observed errors after | Error sample rate |
|---|---:|---:|---:|---:|---:|
| C1 | 140000 | 70000 | 28 | 22 | 1 |
| C2 | 120000 | 70000 | 181 | 234 | 0.5 |
| C3 | 50000 | 70000 | 210 | 204 | 0.5 |
| C4 | 150000 | 80000 | 109 | 205 | 0.25 |
| C5 | 160000 | 80000 | 196 | 230 | 1 |
-->
delta=+0.294pp;cohort=C4
