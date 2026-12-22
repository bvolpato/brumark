---
name: Epoch Time Conversions
description: Convert between epoch timestamps (milliseconds, nanoseconds) and ISO 8601 strings
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Convert the given timestamps between Unix epoch and ISO 8601 format precisely. Ensure accuracy for milliseconds and nanoseconds. All ISO strings must be in UTC.

# Test Cases

## ms_to_iso_1
Convert the Unix epoch in milliseconds `-14182939877` to an ISO 8601 string (UTC).
-->
1969-07-20T20:17:40.123Z

## ms_to_iso_2
Convert the Unix epoch in milliseconds `13574649599999` to an ISO 8601 string (UTC).
-->
2400-02-29T23:59:59.999Z

## ns_to_iso_1
Convert the Unix epoch in nanoseconds `951827696123456789` to an ISO 8601 string with nanosecond precision (UTC).
-->
2000-02-29T12:34:56.123456789Z

## ns_to_iso_2
Convert the Unix epoch in nanoseconds `-999999999` to an ISO 8601 string with nanosecond precision (UTC).
-->
1969-12-31T23:59:59.000000001Z

## iso_to_ms_1
Convert the ISO 8601 string `2038-01-19T03:14:07.999Z` to its Unix epoch in milliseconds.
-->
2147483647999

## iso_to_ms_2
Convert the ISO 8601 string `1900-03-01T00:00:00.001Z` to its Unix epoch in milliseconds.
-->
-2203891199999

## iso_to_ns_1
Convert the ISO 8601 string `2262-04-11T23:47:16.854775807Z` to its Unix epoch in nanoseconds.
-->
9223372036854775807

## iso_to_ns_2
Convert the ISO 8601 string `1960-01-01T12:34:56.123456789Z` to its Unix epoch in nanoseconds.
-->
-315573903876543211
