---
name: ASCII Digit Recognition
description: Identify numbers rendered as ASCII art block digits
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

Identify numbers shown in ASCII art. Each digit is three characters wide, digits are separated by two spaces, and all art uses the star (*) character. If an item contains multiple rendered numbers, return them in top-to-bottom order as a comma-separated list.

# Test Cases

## five_digit_number_1
What number is this?
```text
***  ***  ***    *  ***
* *  * *  * *    *    *
***  * *  ***    *    *
  *  * *  * *    *    *
***  ***  ***    *    *
```
-->
90817

## five_digit_number_2
What number is this?
```text
***  * *  ***  ***  ***
*    * *    *  * *    *
***  ***  ***  * *  ***
* *    *  *    * *    *
***    *  ***  ***  ***
```
-->
64203

## two_rendered_numbers
What numbers are these, from top to bottom?
```text
***  ***    *
  *  * *    *
***  ***    *
  *  * *    *
***  ***    *

***  ***  ***
  *    *  *
  *  ***  ***
  *  *    * *
  *  ***  ***
```
-->
381,726

## four_digit_number
What number is this?
```text
***  ***  ***  * *
*    * *  * *  * *
***  ***  * *  ***
  *    *  * *    *
***  ***  ***    *
```
-->
5904

## five_digit_number_3
What number is this?
```text
***  ***  ***  ***  ***
* *  * *  * *  *    * *
***  * *  ***  ***  ***
* *  * *  * *  * *  * *
***  ***  ***  ***  ***
```
-->
80868

## five_digit_number_4
What number is this?
```text
***  * *  ***  ***  ***
*    * *    *  * *    *
***  ***  ***  * *  ***
* *    *  *    * *    *
***    *  ***  ***  ***
```
-->
64203

## five_digit_number_5
What number is this?
```text
  *  ***  ***  ***  ***
  *    *  * *    *  * *
  *    *  * *  ***  ***
  *    *  * *  *      *
  *    *  ***  ***  ***
```
-->
17029
