---
name: API Compatibility Review
description: Identify compatibility, retry, isolation, and time-handling defects in synthetic APIs
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Identify the primary defect. Output only the shortest precise answer.

# Test Cases

## case_1
An API renames required JSON field `user_id` to `account_id` without accepting the old name or changing the version. What is this?
-->
breaking change
backward-incompatible change
breaking API change
backward incompatibility
Backward-incompatible API change
Backward-incompatible API change.

## case_2
A client parser uses an exhaustive switch over server enum values and throws on unknown values. What can happen when the server adds a value?
-->
forward-compatibility failure
forward compatibility failure
forward incompatibility
client failure on unknown enum
client crash
client crashes on unknown enum values
client throws on unknown enum value
failure on unknown enum
client throws
client fails on unknown enum
Client failure on new enum values.
Client breaks on unknown enum values
Client crashes/fails on unknown enum value (brittle parsing)
Forward-compatibility break: client fails on unknown new enum value
Client crashes/fails on the new unknown enum value (breaking forward compatibility)

## case_3
A client automatically retries `POST /payments` after a timeout, but sends no idempotency key. What risk is introduced?
-->
duplicate side effects
duplicate payments
duplicate charges
duplicate payment
duplicate charge
Double charge
Duplicate-payment risk

## case_4
A response cache key contains only request path and query parameters, while authorization is tenant-specific. What defect is possible?
-->
cross-tenant cache leak
tenant data leak
cross-tenant data leakage
Cross-tenant leak
cross-tenant leak
Cross-tenant cache leakage
Cross-tenant cache leakage (data exposure)
Cross-tenant cache poisoning / data leakage
Cross-tenant cache leakage (cache key collision)

## case_5
A schema removes a protocol field and reuses its numeric tag for a different type. What defect is this?
-->
wire incompatibility
protocol wire incompatibility
protocol tag reuse
wire format incompatibility
field number reuse
protocol buffer tag reuse
field tag reuse incompatibility
schema incompatibility
Tag reuse
field-number reuse
incompatible tag reuse
Wire-format incompatibility
Incompatible field-tag reuse
Wire-incompatible field-tag reuse
Wire-incompatible tag/field-number reuse causing misinterpreted data
Wire-format incompatibility (tag reuse causing data corruption/misinterpretation)

## case_6
A service compares a timezone-naive local timestamp directly with a UTC timestamp. What defect is likely?
-->
timezone bug
timezone comparison bug
timezone comparison error
incorrect time comparison
incorrect timestamp comparison
timezone mismatch
timezone-naive vs UTC comparison error
time offset error
wrong time comparison
Incorrect timezone comparison
Missing timezone normalization
Timezone offset error (incorrect comparison)
