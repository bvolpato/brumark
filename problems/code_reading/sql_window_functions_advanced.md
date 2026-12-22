---
name: Advanced SQL Window Evaluation
description: Predict SQLite-compatible window query results including filtering order
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Each case starts from a fresh SQLite database. Execute the setup, then the query exactly as shown. Output the query's single scalar result; output `NULL` for SQL null.

# Test Cases

## case_1
```sql
CREATE TABLE t(g TEXT, d INT, a INT);
INSERT INTO t VALUES ('A',1,5), ('A',2,8), ('A',3,4), ('B',1,9);
SELECT SUM(a) OVER (
  PARTITION BY g ORDER BY d ROWS BETWEEN 1 PRECEDING AND CURRENT ROW
) FROM t WHERE g='A' AND d=3;
```
-->
4

## case_2
```sql
CREATE TABLE t(n TEXT, s INT);
INSERT INTO t VALUES ('a',20), ('b',35), ('c',35), ('d',10);
SELECT r FROM (
  SELECT n, DENSE_RANK() OVER (ORDER BY s DESC) AS r FROM t
) WHERE n='a';
```
-->
2

## case_3
```sql
CREATE TABLE t(d INT, v INT);
INSERT INTO t VALUES (1,12), (2,7), (3,19), (4,16);
SELECT v - LAG(v) OVER (ORDER BY d) FROM t WHERE d=4;
```
-->
NULL

## case_4
```sql
CREATE TABLE t(team TEXT, n TEXT, p INT);
INSERT INTO t VALUES ('x','A',4), ('x','B',9), ('x','C',9), ('y','D',8);
SELECT n FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY team ORDER BY p DESC, n ASC) AS rn FROM t
) WHERE team='x' AND rn=1;
```
-->
B

## case_5
```sql
CREATE TABLE t(d INT, v INT);
INSERT INTO t VALUES (1,3), (2,-2), (3,7), (4,-1), (5,6);
SELECT total FROM (
  SELECT d, SUM(CASE WHEN v > 0 THEN v ELSE 0 END) OVER (ORDER BY d) AS total FROM t
) WHERE d=5;
```
-->
16
