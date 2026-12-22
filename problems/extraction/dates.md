---
name: Date Extraction
description: Extract dates from text in various formats
type: qa
weight: 0.5
---

# Problem

Extract all dates from the following text. Provide them in YYYY-MM-DD format or as specified:

# Test Cases

## case_1
The meeting is scheduled for January 15, 2024.
-->
2024-01-15
January 15, 2024
01/15/2024

## case_2
Events: March 10, 2024 and April 20, 2024
-->
2024-03-10, 2024-04-20
March 10, 2024, April 20, 2024

## case_3
The deadline is 12/31/2024.
-->
2024-12-31
December 31, 2024
12/31/2024

## case_4
Dates: 2024-06-15, 2024-07-20, and 2024-08-25
-->
2024-06-15, 2024-07-20, 2024-08-25

## case_5
The conference runs from May 1, 2024 to May 5, 2024.
-->
2024-05-01, 2024-05-05
May 1, 2024, May 5, 2024

## case_6
Submit by 02/14/2024.
-->
2024-02-14
February 14, 2024
02/14/2024

## case_7
Important dates: Jan 1, 2024, Feb 14, 2024, Mar 15, 2024
-->
2024-01-01, 2024-02-14, 2024-03-15
January 1, 2024, February 14, 2024, March 15, 2024

## case_8
The event is on 15th of June, 2024.
-->
2024-06-15
June 15, 2024
06/15/2024

## case_9
Dates: 2024-09-01, 2024-10-15, 2024-11-30
-->
2024-09-01, 2024-10-15, 2024-11-30

## case_10
The deadline is December 25, 2024.
-->
2024-12-25
December 25, 2024
12/25/2024
