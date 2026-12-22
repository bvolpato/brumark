---
name: Date Arithmetic
description: Calculate dates by adding or subtracting days, weeks, months, or years
type: qa
weight: 0.5
---

# Problem

Calculate the following dates. Provide answers in YYYY-MM-DD format or as specified:

# Test Cases

## case_1
What is the date 7 days after 2024-01-15?
-->
2024-01-22
January 22, 2024
01/22/2024

## case_2
What is the date 30 days after 2024-02-01?
-->
2024-03-02
March 2, 2024
03/02/2024

## case_3
What is the date 2 weeks after 2024-03-10?
-->
2024-03-24
March 24, 2024
03/24/2024

## case_4
Using calendar-month arithmetic that clamps to the last valid day of the target month, what is the date 1 month after 2024-01-31?
-->
2024-02-29
February 29, 2024
02/29/2024

## case_6
What is the date 100 days after 2024-01-01?
-->
2024-04-10
April 10, 2024
04/10/2024

## case_7
What is the date 7 days before 2024-12-25?
-->
2024-12-18
December 18, 2024
12/18/2024

## case_8
What is the date 3 months after 2024-11-15?
-->
2025-02-15
February 15, 2025
02/15/2025

## case_9
What is the date 1 year and 1 day after 2023-12-31?
-->
2025-01-01
January 1, 2025
01/01/2025

## case_10
What is the date 90 days after 2024-06-01?
-->
2024-08-30
August 30, 2024
08/30/2024

## case_11
What is the date 1 week before 2024-07-04?
-->
2024-06-27
June 27, 2024
06/27/2024

## case_12
What is the date 6 months after 2024-08-15?
-->
2025-02-15
February 15, 2025
02/15/2025

## case_13
What is the date 366 days after 2024-01-01?
-->
2025-01-01
January 1, 2025
01/01/2025

## case_14
Using calendar-month arithmetic that clamps to the last valid day of the target month, what is the date 1 month before 2024-03-31?
-->
2024-02-29
February 29, 2024
02/29/2024

## case_15
What is the date 2 years after 2022-02-28?
-->
2024-02-28
February 28, 2024
02/28/2024

## case_16
How many minutes between 11:00 AM and 2:00 PM?
-->
{{num:180}} (min/minutes)?

## case_17
How many minutes between 11:00 AM and 2:30 PM?
-->
{{num:210}} (min/minutes)?
