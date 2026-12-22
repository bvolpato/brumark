---
name: Staff XL SQL Execution Semantics
description: Execute complex window, recursive, and cohort SQL over large tables
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_expert_problems.py
---

# Problem

Assume SQLite 3 semantics. Evaluate each query exactly in explicit order.
Format each row by joining columns with `|`, then join rows with `;`. Use `NULL`
for SQL NULL and `(no rows)` for an empty result. Output no explanation.

# Test Cases

## case_1
Table `events`:
| user | ts | value |
|---|---|---|
| c | 2 | 8 |
| d | 3 | 8 |
| a | 6 | 1 |
| d | 10 | 6 |
| a | 13 | 8 |
| b | 16 | 2 |
| d | 18 | 7 |
| b | 22 | 1 |
| c | 26 | 6 |
| d | 27 | 7 |
| a | 30 | 1 |
| b | 35 | 4 |
| b | 37 | 5 |
| a | 40 | 9 |
| d | 42 | 3 |
| d | 47 | 7 |
| d | 49 | 6 |
| c | 53 | 6 |
| c | 54 | 4 |
| b | 59 | 9 |
| c | 62 | 1 |
| a | 63 | 6 |
| c | 67 | 6 |
| b | 70 | 1 |
| c | 72 | 4 |
| a | 76 | 9 |
| b | 78 | 8 |
| a | 83 | 8 |
| d | 86 | 3 |
| d | 89 | 5 |
| c | 91 | 9 |
| b | 95 | 3 |
| a | 97 | 8 |
| c | 99 | 8 |
| a | 102 | 7 |
| b | 106 | 9 |
| c | 110 | 8 |
| c | 111 | 4 |
| c | 114 | 5 |
| b | 118 | 7 |
| c | 120 | 3 |
| a | 125 | 5 |
| a | 128 | 4 |
| c | 129 | 1 |
| c | 132 | 3 |
| b | 137 | 4 |
| d | 138 | 7 |
| b | 142 | 8 |

Query:
WITH ordered AS (
  SELECT user, ts, value,
         CASE WHEN ts - LAG(ts) OVER (PARTITION BY user ORDER BY ts) > 7
              THEN 1 ELSE 0 END AS new_session
  FROM events
), labeled AS (
  SELECT user, ts, value,
         SUM(new_session) OVER (
           PARTITION BY user ORDER BY ts ROWS UNBOUNDED PRECEDING
         ) AS session_id
  FROM ordered
)
SELECT user, session_id, COUNT(*), SUM(value)
FROM labeled
GROUP BY user, session_id
HAVING COUNT(*) >= 2
ORDER BY user, session_id
-->
a|0|2|9;a|4|2|17;a|5|2|15;a|6|2|9;b|0|2|3;b|1|2|9;b|8|2|12;c|2|2|10;c|3|3|11;c|6|4|20;c|7|2|4;d|0|2|14;d|3|3|16;d|4|2|8
## case_2
Table `edges`:
| src | dst |
|---|---|
| N01 | N03 |
| N01 | N04 |
| N01 | N08 |
| N01 | N16 |
| N01 | N17 |
| N02 | N10 |
| N02 | N16 |
| N02 | N17 |
| N03 | N05 |
| N03 | N08 |
| N03 | N11 |
| N03 | N17 |
| N03 | N18 |
| N04 | N06 |
| N04 | N11 |
| N04 | N15 |
| N04 | N17 |
| N05 | N06 |
| N05 | N16 |
| N06 | N11 |
| N06 | N15 |
| N07 | N09 |
| N07 | N10 |
| N07 | N12 |
| N08 | N13 |
| N09 | N10 |
| N09 | N11 |
| N09 | N15 |
| N09 | N20 |
| N10 | N11 |
| N10 | N17 |
| N11 | N12 |
| N11 | N16 |
| N11 | N20 |
| N12 | N14 |
| N12 | N15 |
| N12 | N17 |
| N12 | N19 |
| N13 | N16 |
| N13 | N18 |
| N14 | N17 |
| N15 | N19 |
| N15 | N20 |
| N16 | N17 |
| N16 | N18 |
| N16 | N19 |
| N17 | N19 |
| N17 | N20 |
| N18 | N19 |
| N18 | N20 |

Query:
WITH RECURSIVE reach(node) AS (
  VALUES('N01')
  UNION
  SELECT e.dst FROM edges e JOIN reach r ON e.src = r.node
)
SELECT COUNT(*), MIN(node), MAX(node) FROM reach
-->
16|N01|N20
## case_3
Table `ledger`:
| sku | seq | delta |
|---|---|---|
| E | 1 | 1 |
| E | 2 | 30 |
| B | 3 | 15 |
| C | 4 | -18 |
| A | 5 | -17 |
| B | 6 | 14 |
| D | 7 | -17 |
| B | 8 | -10 |
| E | 9 | 25 |
| C | 10 | -18 |
| B | 11 | 7 |
| B | 12 | 10 |
| B | 13 | 28 |
| D | 14 | -11 |
| B | 15 | -17 |
| B | 16 | -20 |
| C | 17 | 25 |
| C | 18 | -8 |
| D | 19 | 16 |
| D | 20 | -19 |
| C | 21 | 21 |
| B | 22 | 26 |
| A | 23 | 26 |
| D | 24 | -17 |
| E | 25 | -19 |
| E | 26 | 16 |
| A | 27 | 2 |
| A | 28 | 21 |
| D | 29 | 1 |
| B | 30 | -17 |
| D | 31 | 13 |
| E | 32 | -12 |
| B | 33 | 1 |
| B | 34 | 18 |
| B | 35 | 25 |
| B | 36 | 17 |
| E | 37 | 20 |
| C | 38 | 24 |
| B | 39 | 21 |
| C | 40 | 12 |
| D | 41 | 7 |
| A | 42 | 23 |
| A | 43 | 10 |
| D | 44 | 3 |
| D | 45 | 30 |
| C | 46 | -15 |
| D | 47 | -20 |
| D | 48 | 9 |
| B | 49 | -15 |
| A | 50 | 12 |
| A | 51 | -2 |
| D | 52 | -9 |
| B | 53 | -2 |
| A | 54 | 18 |
| C | 55 | 15 |
| D | 56 | -5 |
| D | 57 | 0 |
| C | 58 | -11 |
| B | 59 | 16 |
| E | 60 | 14 |

Query:
WITH balances AS (
  SELECT sku, seq,
         SUM(delta) OVER (
           PARTITION BY sku ORDER BY seq ROWS UNBOUNDED PRECEDING
         ) AS balance
  FROM ledger
), ranked AS (
  SELECT sku, balance,
         ROW_NUMBER() OVER (PARTITION BY sku ORDER BY seq DESC) AS latest
  FROM balances
)
SELECT sku, MIN(balance), MAX(CASE WHEN latest = 1 THEN balance END)
FROM ranked GROUP BY sku ORDER BY sku
-->
A|-17|93;B|15|117;C|-36|27;D|-48|-19;E|1|75
## case_4
Table `users`:
| id | plan | signup_week |
|---|---|---|
| 1 | pro | 4 |
| 2 | team | 3 |
| 3 | free | 2 |
| 4 | pro | 4 |
| 5 | team | 3 |
| 6 | free | 4 |
| 7 | free | 4 |
| 8 | free | 1 |
| 9 | free | 3 |
| 10 | team | 1 |
| 11 | team | 3 |
| 12 | free | 2 |
| 13 | pro | 4 |
| 14 | pro | 4 |
| 15 | free | 2 |
| 16 | team | 4 |
| 17 | free | 4 |
| 18 | team | 2 |
| 19 | free | 4 |
| 20 | free | 1 |
| 21 | free | 3 |
| 22 | free | 4 |
| 23 | free | 4 |
| 24 | pro | 1 |
| 25 | free | 1 |
| 26 | pro | 1 |
| 27 | free | 2 |
| 28 | team | 2 |
| 29 | team | 4 |
| 30 | pro | 2 |
| 31 | pro | 4 |
| 32 | pro | 2 |
| 33 | free | 1 |
| 34 | pro | 4 |
| 35 | free | 4 |
| 36 | free | 1 |
| 37 | free | 3 |
| 38 | team | 1 |
| 39 | team | 2 |
| 40 | pro | 2 |

Table `actions`:
| user_id | week | action |
|---|---|---|
| 21 | 2 | pay |
| 18 | 4 | login |
| 8 | 2 | use |
| 32 | 4 | pay |
| 38 | 1 | use |
| 40 | 3 | pay |
| 14 | 6 | pay |
| 3 | 4 | pay |
| 8 | 4 | pay |
| 31 | 6 | pay |
| 38 | 6 | use |
| 31 | 6 | login |
| 39 | 1 | pay |
| 17 | 1 | login |
| 22 | 5 | login |
| 17 | 5 | login |
| 22 | 2 | use |
| 16 | 5 | use |
| 12 | 1 | login |
| 32 | 6 | use |
| 13 | 6 | use |
| 28 | 3 | login |
| 29 | 6 | login |
| 1 | 4 | login |
| 38 | 5 | use |
| 32 | 6 | pay |
| 28 | 2 | login |
| 9 | 4 | use |
| 2 | 6 | login |
| 32 | 4 | login |
| 11 | 5 | use |
| 7 | 2 | pay |
| 14 | 1 | login |
| 20 | 2 | login |
| 32 | 1 | use |
| 24 | 5 | use |
| 29 | 5 | login |
| 28 | 6 | use |
| 39 | 3 | use |
| 10 | 3 | pay |
| 27 | 1 | use |
| 22 | 6 | use |
| 26 | 6 | use |
| 1 | 6 | login |
| 28 | 6 | login |
| 30 | 3 | use |
| 32 | 5 | use |
| 5 | 6 | login |
| 16 | 4 | login |
| 11 | 1 | pay |
| 32 | 1 | use |
| 17 | 6 | use |
| 28 | 4 | login |
| 21 | 2 | login |
| 11 | 2 | login |
| 21 | 5 | use |
| 28 | 5 | pay |
| 37 | 1 | use |
| 29 | 1 | login |
| 12 | 3 | pay |
| 20 | 5 | login |
| 17 | 4 | use |
| 29 | 6 | login |
| 14 | 3 | pay |
| 34 | 5 | login |
| 18 | 2 | pay |
| 13 | 4 | use |
| 39 | 3 | use |
| 23 | 2 | login |
| 1 | 6 | login |
| 20 | 4 | pay |
| 16 | 1 | use |
| 16 | 4 | login |
| 13 | 2 | pay |
| 22 | 1 | use |
| 23 | 3 | use |
| 27 | 1 | pay |
| 22 | 3 | use |
| 12 | 4 | use |
| 1 | 6 | pay |
| 2 | 4 | pay |
| 24 | 3 | use |
| 13 | 4 | login |
| 6 | 4 | pay |
| 33 | 6 | login |
| 7 | 5 | use |
| 9 | 4 | use |
| 37 | 1 | pay |
| 31 | 3 | login |
| 12 | 6 | pay |

Query:
SELECT u.plan,
COUNT(DISTINCT u.id),
COUNT(DISTINCT CASE WHEN a.week BETWEEN u.signup_week AND u.signup_week + 1
                    THEN u.id END),
COUNT(DISTINCT CASE WHEN a.action = 'pay' THEN u.id END)
FROM users u LEFT JOIN actions a ON a.user_id = u.id
GROUP BY u.plan ORDER BY u.plan
-->
free|19|8|9;pro|11|5|6;team|10|7|6
## case_5
Table `health`:
| service | minute | status |
|---|---|---|
| db | 0 | ok |
| worker | 1 | bad |
| worker | 2 | ok |
| worker | 3 | bad |
| api | 4 | ok |
| worker | 5 | ok |
| worker | 6 | bad |
| api | 7 | bad |
| api | 8 | ok |
| api | 9 | ok |
| worker | 10 | ok |
| worker | 11 | ok |
| db | 12 | ok |
| worker | 13 | ok |
| worker | 14 | ok |
| db | 15 | ok |
| api | 16 | bad |
| db | 17 | ok |
| api | 18 | bad |
| db | 19 | ok |
| api | 20 | ok |
| worker | 21 | ok |
| worker | 22 | bad |
| db | 23 | ok |
| db | 24 | bad |
| db | 25 | ok |
| worker | 26 | ok |
| api | 27 | ok |
| api | 28 | ok |
| api | 29 | bad |
| worker | 30 | ok |
| db | 31 | bad |
| worker | 32 | ok |
| worker | 33 | ok |
| db | 34 | bad |
| worker | 35 | ok |
| api | 36 | ok |
| worker | 37 | ok |
| api | 38 | bad |
| db | 39 | ok |

Query:
WITH flags AS (
  SELECT service, minute, status,
         CASE WHEN status = LAG(status) OVER (
           PARTITION BY service ORDER BY minute
         ) THEN 0 ELSE 1 END AS changed
  FROM health
), islands AS (
  SELECT service, minute, status,
         SUM(changed) OVER (
           PARTITION BY service ORDER BY minute ROWS UNBOUNDED PRECEDING
         ) AS grp
  FROM flags
), runs AS (
  SELECT service, grp, COUNT(*) AS length
  FROM islands WHERE status = 'bad'
  GROUP BY service, grp
)
SELECT service, MAX(length) FROM runs GROUP BY service ORDER BY service
-->
api|2;db|2;worker|1
