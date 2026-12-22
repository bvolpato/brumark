---
name: Multi-Step Instructions
description: Follow complex multi-step instructions where each step depends on the previous one
type: qa
weight: 3
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Complete all steps of multi-step instructions in the correct order"
---

# Problem

Follow each set of instructions step by step. Output only the final result.

# Test Cases

## case_1
Start with 150. Multiply by 3. Subtract 58. Divide by 7. Add the square of 4. What do you get?
-->
72

## case_2
Take "OBSERVABILITY". Remove all vowels. Rotate the remaining string left by 3 characters. Reverse it. Convert to lowercase.
-->
rsbytlbv

## case_3
Start with [7, 2, 9, 4, 6]. Keep only odd values. Square each remaining value. Reverse the list. Join values with commas and no spaces.
-->
81,49

## case_4
List integers from 3 through 18 inclusive. Keep values divisible by 3 but not by 2. Square them. Join results with colons.
-->
9:81:225

## case_5
Take "Layered State Trace". Convert to lowercase. Replace spaces with underscores. Split from the left into chunks of 4 characters, keeping a shorter final chunk. Reverse chunk order. Join chunks with "|".
-->
ace|e_tr|stat|red_|laye

## case_6
Interpret hexadecimal 2F as an integer. Add 37. Convert the result to an 8-character binary string padded with leading zeroes.
-->
01010100

## case_7
Start with Jan, Feb, Mar, Apr, May, Jun, Jul, Aug, Sep, Oct. Keep every third item starting with the second item. Reverse the kept items. Join them with "/".
-->
Aug/May/Feb

## case_8
Start with 2197. Take the cube root. Square the result. Subtract 4 factorial.
-->
145

## case_9
Take "instrumentation requires rigor". Remove spaces. Using 1-based positions, count vowels only at odd-numbered positions.
-->
7

## case_10
Take "ABCDEFGHIJKLMNO". Remove characters at 1-based prime-numbered positions. Reverse the remaining string.
-->
ONLJIHFDA
