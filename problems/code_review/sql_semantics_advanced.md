---
name: Staff SQL Semantics Review
description: Identify subtle null, join, aggregation, window, and pagination errors
type: qa
weight: 20
metadata:
  synthetic: true
  answer_format: multiple_choice
---

# Problem

For each scenario, choose the best answer. Output only the option letter.

# Test Cases

## case_1
`customer_id NOT IN (SELECT customer_id FROM blocked)` returns no rows when `blocked.customer_id` contains one `NULL`. Which rewrite preserves the intended anti-join?

A. Add `DISTINCT`
B. Use a correlated `NOT EXISTS`
C. Replace `NOT IN` with `IN`
D. Add `ORDER BY`
-->
B

## case_2
```
FROM accounts a
LEFT JOIN payments p ON p.account_id = a.id
WHERE p.status = 'failed'
```
What happened to accounts with no payments?

A. They were removed, making this effectively an inner join
B. They remain with a null status
C. They are duplicated once
D. They move to the end of the result
-->
A

## case_3
Orders join order items and refunds, both one-to-many. `SUM(order_items.amount)` is inflated when an order has multiple refunds. What is the safest fix?

A. Add `DISTINCT` to every selected column
B. Group only by order ID after the join
C. Pre-aggregate each one-to-many relation before joining
D. Replace all joins with cross joins
-->
C

## case_4
```
SUM(amount) OVER (ORDER BY created_at)
```
Rows sharing `created_at` receive the same cumulative total because the database's default frame groups peers. Which explicit frame gives row-by-row accumulation?

A. `RANGE BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING`
B. `GROUPS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`
C. `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`
D. `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`
-->
D

## case_5
Keyset pagination orders by `created_at DESC` but the cursor stores only `created_at`. What must be added?

A. An offset
B. A unique tie-breaker such as `id` in both ordering and cursor predicate
C. A larger page size
D. A count query
-->
B

## case_6
`AVG(response_ms)` is computed after joining requests to a tags table with a variable number of tags per request. What bias is introduced?

A. Requests with more tags receive more weight
B. Requests with no tags receive more weight
C. Integer overflow is guaranteed
D. The average becomes a median
-->
A

## case_7
In a dialect where integer divided by integer produces integer, `errors / requests` is zero for 5 errors and 100 requests. What is the direct fix?

A. Cast one operand to a decimal type
B. Add an index
C. Use `COUNT(DISTINCT errors)`
D. Reverse the operands
-->
A

## case_8
```
SELECT parent.id, COUNT(*)
FROM parent
LEFT JOIN child ON child.parent_id = parent.id
GROUP BY parent.id
```
What should replace `COUNT(*)` to report zero for parents with no children?

A. `COUNT(parent.id)`
B. `SUM(parent.id)`
C. `COUNT(child.id)`
D. `COUNT(DISTINCT parent.id)`
-->
C

## case_9
Table `blocked(customer_id)` contains `(2), (NULL)`. For candidate IDs `1,2,3`, how many rows satisfy `id NOT IN (SELECT customer_id FROM blocked)`?

A. 0
B. 1
C. 2
D. 3
-->
A

## case_10
Parents are `1,2,3`. Children have parent IDs `1,1,3`. A left join groups by parent and returns `COUNT(*)` and `COUNT(child.id)`. What pair is returned for parent 2?

A. `(0,0)`
B. `(1,0)`
C. `(1,1)`
D. `(2,0)`
-->
B

## case_11
Rows ordered by score are `(10,a), (10,b), (20,c)`. For `SUM(score) OVER (ORDER BY score)` with the default peer-grouping frame, what cumulative sums are assigned?

A. `10,20,40`
B. `20,20,40`
C. `10,10,30`
D. `20,30,40`
-->
B

## case_12
Orders are `(o1=$100, o2=$50)`. `o1` has two items and three refunds; `o2` has one item and no refunds. After joining both one-to-many tables, how many joined rows represent `o1`?

A. 2
B. 3
C. 5
D. 6
-->
D

## case_13
Rows ordered by `(ts DESC, id DESC)` are `(5,9), (5,7), (5,4), (4,8)`. Cursor is `(5,7)`. Which rows satisfy tuple `< (5,7)`?

A. `(5,9)` only
B. `(5,4), (4,8)`
C. `(5,7), (5,4)`
D. `(4,8)` only
-->
B

## case_14
In integer arithmetic, a group has `errors=7`, `requests=200`. Which expression yields `0.035`?

A. `errors / requests`
B. `CAST(errors AS DECIMAL) / requests`
C. `requests / errors`
D. `COUNT(errors) / requests`
-->
B
