---
name: Staff XL SQL Execution Review
description: Execute subtle joins, null predicates, windows, fanout, and rankings by inspection
type: qa
weight: 30
metadata:
  synthetic: true
---

# Problem

Execute each SQLite-compatible setup and query. Output rows in query order, columns separated by `:`, rows separated by `|`. Output `EMPTY` for no rows.

# Test Cases

## case_1
```sql
CREATE TABLE events(service TEXT, minute INT, errors INT);
INSERT INTO events VALUES
  ('api',1,3),('api',2,5),('api',2,7),('api',3,2),
  ('web',1,4),('web',3,6);

SELECT service, minute, errors,
       SUM(errors) OVER (PARTITION BY service ORDER BY minute)
FROM events
ORDER BY service, minute, errors;
```
-->
api:1:3:3|api:2:5:15|api:2:7:15|api:3:2:17|web:1:4:4|web:3:6:10

## case_2
```sql
CREATE TABLE parent(id INT);
CREATE TABLE child(id INT, parent_id INT);
INSERT INTO parent VALUES (1),(2),(3),(4);
INSERT INTO child VALUES (10,1),(11,1),(12,3),(13,3),(14,3);

SELECT p.id, COUNT(*), COUNT(c.id)
FROM parent p
LEFT JOIN child c ON c.parent_id = p.id
GROUP BY p.id
ORDER BY p.id;
```
-->
1:2:2|2:1:0|3:3:3|4:1:0

## case_3
```sql
CREATE TABLE candidate(id INT);
CREATE TABLE blocked(id INT);
INSERT INTO candidate VALUES (1),(2),(3),(4);
INSERT INTO blocked VALUES (2),(NULL),(4);

SELECT id
FROM candidate
WHERE id NOT IN (SELECT id FROM blocked)
ORDER BY id;
```
-->
EMPTY

## case_4
```sql
CREATE TABLE orders(id INT, total INT);
CREATE TABLE items(order_id INT, sku TEXT);
CREATE TABLE refunds(order_id INT, amount INT);
INSERT INTO orders VALUES (1,100),(2,80),(3,50);
INSERT INTO items VALUES
  (1,'a'),(1,'b'),(2,'c'),(3,'d'),(3,'e'),(3,'f');
INSERT INTO refunds VALUES (1,10),(1,20),(3,5),(3,5);

SELECT o.id, COUNT(*) AS joined_rows, SUM(o.total) AS inflated_total
FROM orders o
JOIN items i ON i.order_id = o.id
LEFT JOIN refunds r ON r.order_id = o.id
GROUP BY o.id
ORDER BY o.id;
```
-->
1:4:400|2:1:80|3:6:300

## case_5
```sql
CREATE TABLE scores(team TEXT, player TEXT, score INT);
INSERT INTO scores VALUES
  ('a','p1',10),('a','p2',10),('a','p3',8),('a','p4',7),
  ('b','q1',9),('b','q2',8),('b','q3',8),('b','q4',6);

WITH ranked AS (
  SELECT *,
         DENSE_RANK() OVER (PARTITION BY team ORDER BY score DESC) AS r
  FROM scores
)
SELECT team, player, score, r
FROM ranked
WHERE r <= 2
ORDER BY team, r, player;
```
-->
a:p1:10:1|a:p2:10:1|a:p3:8:2|b:q1:9:1|b:q2:8:2|b:q3:8:2

## case_6
```sql
CREATE TABLE events(user TEXT, ts INT);
INSERT INTO events VALUES
  ('u1',1),('u1',5),('u1',40),('u1',45),('u1',90),
  ('u2',2),('u2',30),('u2',31),('u2',70);

WITH lagged AS (
  SELECT *, LAG(ts) OVER (PARTITION BY user ORDER BY ts) AS previous_ts
  FROM events
),
tagged AS (
  SELECT *,
         CASE WHEN previous_ts IS NULL OR ts-previous_ts>20 THEN 1 ELSE 0 END AS new_session
  FROM lagged
),
sessioned AS (
  SELECT *,
         SUM(new_session) OVER (
           PARTITION BY user ORDER BY ts ROWS UNBOUNDED PRECEDING
         ) AS session_id
  FROM tagged
)
SELECT user, ts, session_id
FROM sessioned
ORDER BY user, ts;
```
-->
u1:1:1|u1:5:1|u1:40:2|u1:45:2|u1:90:3|u2:2:1|u2:30:2|u2:31:2|u2:70:3

## case_7
```sql
CREATE TABLE sales(region TEXT, rep TEXT, amount INT);
INSERT INTO sales VALUES
  ('e','a',40),('e','a',20),('e','b',55),('e','c',55),('e','d',10),
  ('w','p',70),('w','q',30),('w','q',45),('w','r',60),('w','s',5);

WITH totals AS (
  SELECT region, rep, SUM(amount) AS total
  FROM sales
  GROUP BY region, rep
),
ranked AS (
  SELECT *,
         DENSE_RANK() OVER (PARTITION BY region ORDER BY total DESC) AS r
  FROM totals
)
SELECT region, rep, total, r
FROM ranked
WHERE r <= 2
ORDER BY region, r, rep;
```
-->
e:a:60:1|e:b:55:2|e:c:55:2|w:q:75:1|w:p:70:2

## case_8
```sql
CREATE TABLE account(id INT);
CREATE TABLE invoice(id INT, account_id INT, amount INT, status TEXT);
CREATE TABLE payment(invoice_id INT, amount INT);
INSERT INTO account VALUES (1),(2),(3),(4),(5);
INSERT INTO invoice VALUES
  (10,1,100,'open'),(11,1,80,'open'),(12,2,50,'paid'),
  (13,3,120,'open'),(14,3,30,'open'),(15,4,90,'open');
INSERT INTO payment VALUES (10,40),(10,20),(13,120),(15,30);

WITH paid AS (
  SELECT invoice_id, SUM(amount) AS paid
  FROM payment
  GROUP BY invoice_id
),
due AS (
  SELECT i.account_id, SUM(i.amount-COALESCE(p.paid,0)) AS due
  FROM invoice i
  LEFT JOIN paid p ON p.invoice_id=i.id
  WHERE i.status='open'
  GROUP BY i.account_id
)
SELECT a.id, COALESCE(d.due,0)
FROM account a
LEFT JOIN due d ON d.account_id=a.id
ORDER BY a.id;
```
-->
1:120|2:0|3:30|4:60|5:0
