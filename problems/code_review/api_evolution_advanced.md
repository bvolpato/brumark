---
name: Staff API Evolution Review
description: Review optimistic concurrency, retries, cursors, signatures, and compatibility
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
Two clients read resource version 12 and both send updates. The later request silently overwrites the first. Which protocol prevents the lost update?

A. `If-Match` with the version-12 ETag
B. A longer client timeout
C. Response compression
D. A random request ID
-->
A

## case_2
A server adds enum value `ARCHIVED`. Older clients reject any unknown value and fail the whole response. What client behavior is needed?

A. Cache the enum forever
B. Treat unknown values as a forward-compatible fallback
C. Retry until the value changes
D. Sort enum values alphabetically
-->
B

## case_3
A protocol field is removed, then its numeric tag is reused for a different type. What is the correct schema practice?

A. Reuse tags only for strings
B. Reuse tags after one release
C. Reserve removed field numbers permanently
D. Renumber every remaining field
-->
C

## case_4
An API orders records by `(updated_at DESC, id DESC)` but its cursor stores only `updated_at`. What must the cursor include?

A. The page number
B. The total record count
C. The user's timezone
D. Both ordering values
-->
D

## case_5
Authorization is tenant-specific, but a response-cache key contains only method, path, and query string. What is missing?

A. Tenant or authorization scope
B. User-agent
C. Response size
D. Server hostname
-->
A

## case_6
A webhook signature is defined over exact request bytes. Middleware parses JSON and then reserializes it before verification. Why can valid signatures fail?

A. JSON cannot be signed
B. Reserialization can change the signed byte sequence
C. Hashes require sorted keys
D. Webhooks cannot contain whitespace
-->
B

## case_7
An HTTP `Retry-After` header may contain either seconds or an HTTP date. A client parses every value as an integer. What must change?

A. Ignore the header
B. Always wait one second
C. Support both allowed forms
D. Parse it as a floating-point status code
-->
C

## case_8
Idempotency key `abc` is used by two different authenticated customers. A global key table returns one customer's result to the other. What scope is required?

A. Key only
B. Timestamp only
C. Response status only
D. Principal and operation, in addition to key
-->
D

## case_9
Idempotency is scoped by `(principal, operation, key)`. Requests are:

1. `(A, charge, k1, $10)`
2. `(A, refund, k1, $10)`
3. `(A, charge, k1, $10)`
4. `(B, charge, k1, $20)`

How many distinct side effects occur?

A. 1
B. 2
C. 3
D. 4
-->
C

## case_10
At 12:00:00 UTC, a server returns `Retry-After: Wed, 09 Jun 2026 12:02:30 GMT`. Ignoring network delay, how long should the client wait?

A. 30 seconds
B. 120 seconds
C. 150 seconds
D. 230 seconds
-->
C

## case_11
Resource starts version 7, value 10.

1. Client A sends `If-Match: 7`, value 12.
2. Client B sends `If-Match: 7`, value 15.
3. B rereads and retries against current version, value 15.

What final `(version, value)` results if each accepted update increments version?

A. `(8,12)`
B. `(8,15)`
C. `(9,12)`
D. `(9,15)`
-->
D

## case_12
Records ordered `(score DESC, id DESC)` are `(9,5), (9,3), (8,8), (8,2)`. Cursor is `(9,3)`. Which next two IDs are returned by tuple `< (9,3)`?

A. `5,3`
B. `3,8`
C. `8,2`
D. `2` only
-->
C

## case_13
Webhook signing input is exact bytes. Sender signs `{"a":1,"b":2}`. Receiver verifies reserialized bytes `{"b":2,"a":1}`. JSON values are equivalent. Is the signature expected to match?

A. Yes, because object key order is irrelevant semantically
B. Yes, if both parse successfully
C. No, because signed bytes differ
D. No, because JSON cannot be signed
-->
C

## case_14
A token bucket has capacity 10 and refills 2 tokens/second. It is empty at time 0. Requests cost 3 tokens at times 1, 2, 2, and 4 seconds; refill is applied before each request. How many requests are admitted?

A. 1
B. 2
C. 3
D. 4
-->
B
