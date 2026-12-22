---
name: Staff Patch Risk Prioritization
description: Identify the highest-impact correctness or security defect in compact patches
type: qa
weight: 20
metadata:
  synthetic: true
  answer_format: multiple_choice
---

# Problem

For each patch scenario, choose the highest-impact defect. Output only the option letter.

# Test Cases

## case_1
```
cache_key = request.path + "?" + request.query_string
return shared_cache.get(cache_key)
```
Responses depend on authenticated tenant. What is the primary risk?

A. Cache fragmentation
B. Cross-tenant data exposure
C. Slow string concatenation
D. Missing compression
-->
B

## case_2
```
for attempt in range(3):
    try:
        return post("/transfer", json=payload)
    except Timeout:
        continue
```
The endpoint creates money transfers and has no idempotency key. What is the primary risk?

A. Duplicate transfers
B. Slow serialization
C. Excessive logging
D. DNS caching
-->
A

## case_3
```
command = f"convert {user_filename} output.png"
subprocess.run(command, shell=True)
```
What is the primary risk?

A. Integer overflow
B. Lost update
C. Shell injection
D. Deadlock
-->
C

## case_4
```
path = f"/tmp/report-{request_id}"
with open(path, "w") as output:
    output.write(secret_report)
```
`request_id` is predictable and the process follows symlinks. What is the primary risk?

A. Symlink-based arbitrary file overwrite
B. Slow disk writes
C. Invalid JSON
D. Cache stampede
-->
A

## case_5
```
rows.sort((a, b) -> a.timestamp - b.timestamp);
```
`timestamp` is a signed 64-bit integer. What is the primary correctness risk?

A. Stable sorting
B. Comparator overflow and invalid ordering
C. Memory visibility
D. SQL injection
-->
B

## case_6
```
try:
    authorize(request)
except AuthServiceUnavailable:
    return allow(request)
```
What is the primary risk?

A. Fail-open authorization
B. Slow exception creation
C. Duplicate metrics
D. Excessive retries
-->
A

## case_7
```
token = headers.get("X-Admin-Token", DEFAULT_ADMIN_TOKEN)
if token == configured_token:
    grant_admin()
```
What is the primary risk?

A. Header names are case-insensitive
B. Missing headers fall back to a privileged credential
C. String comparison is too fast
D. Tokens cannot be configured
-->
B

## case_8
```
SELECT * FROM jobs
WHERE state = 'ready'
ORDER BY priority DESC
LIMIT 100
FOR UPDATE;
```
Multiple workers run this query and blocked workers wait on the same rows. Which addition improves concurrent claiming?

A. `SKIP LOCKED`
B. `DISTINCT`
C. `UNION`
D. `OFFSET 100`
-->
A

## case_9
```
size = int(headers["Content-Length"])
if size < 10 * 1024 * 1024:
    buffer = allocate(size)
```
`size` is later converted to an unsigned allocation length. What input class is most dangerous?

A. A negative content length
B. A content length of zero
C. A content length of one
D. A missing content type
-->
A

## case_10
```
if os.path.exists(path):
    return open(path).read()
```
An attacker can replace `path` between the check and open. What defect is this?

A. SQL injection
B. TOCTOU race
C. Integer truncation
D. Dead code
-->
B

## case_11
```
url = request.args["url"]
return http_client.get(url).body
```
The service can reach cloud metadata endpoints. What is the primary risk?

A. Cross-site scripting
B. CSRF
C. SSRF
D. Clickjacking
-->
C

## case_12
```
try:
    apply_changes(tx)
finally:
    tx.commit()
```
What is the highest-impact defect?

A. Failed operations can still commit partial state
B. Commit is too slow
C. Transactions cannot use `finally`
D. Exceptions are always swallowed
-->
A

## case_13
```
logger.info("login failed", extra={"token": request.token, "user": user_id})
```
Logs are exported to broad internal audiences. What is the primary risk?

A. Log ordering
B. Credential disclosure
C. Missing debug symbols
D. Slow JSON encoding
-->
B

## case_14
```
role = payload.get("role") or stored_role
save_user(role=role)
```
The endpoint is user-editable and `role` should never be client-controlled. What is the primary defect?

A. Mass assignment of a privileged field
B. Cache invalidation
C. Lost wakeup
D. Query fanout
-->
A
