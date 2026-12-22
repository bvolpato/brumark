---
name: Staff Hard Patch Failure Review
description: Identify subtle concurrency, transaction, SQL, and lifecycle defects
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

Use only these labels:

- `CHECK_THEN_ACT`: correctness depends on an unsynchronized check then mutation.
- `CLOSE_SEND_RACE`: a channel can close while another goroutine sends.
- `LOCK_ORDER`: inconsistent lock order permits deadlock.
- `EARLY_PUBLISH`: external event is published before its transaction commits.
- `RETRY_DUPLICATE`: retry performs a side effect before deduplication.
- `NULL_FILTER`: a post-join predicate unintentionally removes unmatched rows.
- `STALE_CACHE_KEY`: a declared input affecting output is absent from cache key.
- `RESOURCE_LEAK`: an acquired resource is not released on every later return.
- `EARLY_ACK`: work is acknowledged before durable state commits.
- `PARTIAL_COMMIT`: one logical invariant spans independent transactions.
- `TIME_OF_CHECK`: checked path identity can change before use.
- `LOST_WAKEUP`: condition wait is not guarded by a rechecking loop.

Output every applicable label alphabetically, comma-separated, with no prose.

# Test Cases

## case_1
```go
if _, ok := cache[key]; !ok {
    cache[key] = load(key)
}
```
-->
CHECK_THEN_ACT
## case_2
```go
go func() { jobs <- job }()
close(jobs)
```
-->
CLOSE_SEND_RACE
## case_3
```text
request path: lock(account); lock(index)
compactor:    lock(index);   lock(account)
```
-->
LOCK_ORDER
## case_4
```python
tx = db.begin()
tx.insert(row)
events.publish("created", row.id)
tx.commit()
```
-->
EARLY_PUBLISH
## case_5
```python
for attempt in retries:
    balance += amount
    if dedupe.insert(request_id):
        return "ok"
```
-->
RETRY_DUPLICATE
## case_6
```sql
SELECT p.id
FROM parent p LEFT JOIN child c ON c.parent_id = p.id
WHERE c.active = true;
```
-->
NULL_FILTER
## case_7
```yaml
cache-key: "${compiler}-${source_hash}"
inputs:
  - source
  - compiler
  - dependency_lockfile
```
-->
STALE_CACHE_KEY
## case_8
```go
resp, err := client.Do(req)
if err != nil { return err }
if resp.StatusCode != 200 { return fmt.Errorf("bad status") }
defer resp.Body.Close()
```
-->
RESOURCE_LEAK
## case_9
```python
message.ack()
db.transaction(lambda tx: tx.apply(message))
```
-->
EARLY_ACK
## case_10
```python
db.transaction(lambda tx: tx.update_order(order))
db.transaction(lambda tx: tx.insert_audit(order))
```
-->
PARTIAL_COMMIT
## case_11
```python
if os.path.exists(path) and owner(path) == expected:
    return open(path).read()
```
-->
TIME_OF_CHECK
## case_12
```go
mu.Lock()
if len(queue) == 0 {
    cond.Wait()
}
item := queue[0]
mu.Unlock()
```
-->
LOST_WAKEUP
