---
name: Operational Table Calculations
description: Calculate engineering metrics from compact synthetic operational tables
type: qa
weight: 8
metadata:
  synthetic: true
---

# Problem

Read each table and calculate the requested value. Output only the answer.

# Test Cases

## case_1
```
+-----------------+---------+---------+
| Completed tasks | Minutes | Workers |
+-----------------+---------+---------+
| 960             | 40      | 4       |
+-----------------+---------+---------+
```

What is average completed tasks per worker per minute?
-->
6

## case_2
```
+-----------+----------+--------+
| Service   | Requests | Errors |
+-----------+----------+--------+
| api       | 120,000  | 240    |
| worker    | 80,000   | 80     |
| scheduler | 50,000   | 180    |
+-----------+----------+--------+
```

What is the aggregate error rate?
-->
0.2%
0.20%

## case_3
| Category | Score | Weight |
|---|---:|---:|
| correctness | 80% | 2 |
| reliability | 60% | 5 |
| efficiency | 90% | 3 |

What is the weighted score?
-->
73%

## case_4
| Split | Rows | Duplicate rows |
|---|---:|---:|
| train | 800 | 24 |
| test | 200 | 20 |

What percentage of the test split is duplicated?
-->
10%

## case_5
| Worker type | Count | Hours | Cost/hour |
|---|---:|---:|---:|
| large | 3 | 4 | $2.50 |
| small | 2 | 8 | $1.80 |

What is total cost?
-->
$58.80
58.80

## case_6
| Service | Before p95 | After p95 |
|---|---:|---:|
| A | 200 ms | 300 ms |
| B | 500 ms | 650 ms |
| C | 80 ms | 140 ms |

Which service has the largest percentage regression?
-->
service C
C

## case_7
| Token class | Tokens | Price per million |
|---|---:|---:|
| uncached | 100,000,000 | $3.00 |
| cached | 900,000,000 | $0.30 |

What is total token cost?
-->
$570
570

## case_8
| Run | Corpus | State |
|---|---|---|
| A | current | complete |
| B | current | partial |
| C | stale | complete |
| D | current | complete |

How many runs are both current and complete?
-->
2
