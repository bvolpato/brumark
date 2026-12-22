---
name: Staff Hard SQL Result Semantics
description: Evaluate joins, NULLs, grouping, and window frames exactly
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

Assume SQLite 3 semantics. Evaluate each query exactly in its explicit order.
Format each row by joining columns with `|`, then join rows with `;`. Use `NULL`
for SQL NULL and `(no rows)` for an empty result. Output no explanation.

# Test Cases

## case_1
Table `users`:
| id |
|---|
| 1 |
| 2 |
| 3 |
| 4 |
Table `events`:
| user_id | kind |
|---|---|
| 1 | ok |
| 1 | bad |
| 2 | ok |
| 4 | bad |

Query:
SELECT u.id, COUNT(e.kind)
FROM users u LEFT JOIN events e ON e.user_id = u.id
WHERE e.kind <> 'bad'
GROUP BY u.id ORDER BY u.id
-->
1|1;2|1
## case_2
Table `users`:
| id |
|---|
| 1 |
| 2 |
| 3 |
| 4 |
Table `events`:
| user_id | kind |
|---|---|
| 1 | ok |
| 1 | bad |
| 2 | ok |
| 4 | bad |

Query:
SELECT u.id, COUNT(e.kind)
FROM users u LEFT JOIN events e
  ON e.user_id = u.id AND e.kind <> 'bad'
GROUP BY u.id ORDER BY u.id
-->
1|1;2|1;3|0;4|0
## case_3
Table `a`:
| x |
|---|
| 1 |
| 2 |
| 3 |
| 4 |
Table `b`:
| x |
|---|
| 2 |
| NULL |

Query:
SELECT x FROM a WHERE x NOT IN (SELECT x FROM b) ORDER BY x
-->
(no rows)
## case_4
Table `a`:
| x |
|---|
| 1 |
| 2 |
| 3 |
| 4 |
Table `b`:
| x |
|---|
| 2 |
| NULL |

Query:
SELECT a.x FROM a
WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.x = a.x)
ORDER BY a.x
-->
1;3;4
## case_5
Table `t`:
| g | v |
|---|---|
| a | 1 |
| a | NULL |
| a | 3 |
| b | NULL |
| b | 5 |

Query:
SELECT g, COUNT(*), COUNT(v), SUM(v)
FROM t GROUP BY g ORDER BY g
-->
a|3|2|4;b|2|1|5
## case_6
Table `t`:
| id | k | v |
|---|---|---|
| 1 | 1 | 5 |
| 2 | 1 | 7 |
| 3 | 2 | 11 |
| 4 | 2 | 13 |
| 5 | 3 | 17 |

Query:
SELECT id, SUM(v) OVER (
  ORDER BY k ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
) FROM t ORDER BY id
-->
1|5;2|12;3|23;4|36;5|53
## case_7
Table `t`:
| id | k | v |
|---|---|---|
| 1 | 1 | 5 |
| 2 | 1 | 7 |
| 3 | 2 | 11 |
| 4 | 2 | 13 |
| 5 | 3 | 17 |

Query:
SELECT id, SUM(v) OVER (
  ORDER BY k RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
) FROM t ORDER BY id
-->
1|12;2|12;3|36;4|36;5|53
## case_8
Table `t`:
| id | score |
|---|---|
| 1 | 9 |
| 2 | 9 |
| 3 | 7 |
| 4 | 5 |
| 5 | 5 |

Query:
SELECT id,
RANK() OVER (ORDER BY score DESC),
DENSE_RANK() OVER (ORDER BY score DESC)
FROM t ORDER BY id
-->
1|1|1;2|1|1;3|3|2;4|4|3;5|4|3
## case_9
Table `t`:
| x |
|---|
| 1 |
| 1 |
| 2 |
| 3 |

Query:
SELECT x, COUNT(*) FROM (
  SELECT x FROM t UNION ALL SELECT x FROM t WHERE x >= 2
) GROUP BY x ORDER BY x
-->
1|2;2|2;3|2
## case_10
Table `orders`:
| customer | amount |
|---|---|
| a | 5 |
| a | 9 |
| a | 9 |
| b | 4 |
| b | 8 |
| c | 3 |

Query:
SELECT customer, amount FROM orders o
WHERE amount = (
  SELECT MAX(amount) FROM orders i WHERE i.customer = o.customer
) ORDER BY customer, amount
-->
a|9;a|9;b|8;c|3
## case_11
Table `edges`:
| src | dst |
|---|---|
| a | b |
| a | c |
| b | c |
| c | a |
| c | d |

Query:
SELECT e1.src, COUNT(DISTINCT e2.dst)
FROM edges e1 JOIN edges e2 ON e1.dst = e2.src
WHERE e2.dst <> e1.src
GROUP BY e1.src ORDER BY e1.src
-->
a|2;b|2;c|1
## case_12
Table `t`:
| id | v |
|---|---|
| 1 | 10 |
| 2 | NULL |
| 3 | 4 |
| 4 | 10 |
| 5 | NULL |

Query:
SELECT
SUM(CASE WHEN v = 10 THEN 1 ELSE 0 END),
SUM(CASE WHEN v <> 10 THEN 1 ELSE 0 END),
COUNT(v)
FROM t
-->
2|1|3
