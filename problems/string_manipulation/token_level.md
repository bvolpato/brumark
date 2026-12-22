---
name: Token-Level String Manipulation
description: Tasks requiring character-by-character processing that LLMs tokenize poorly
type: qa
weight: 1.0
metadata:
  optional_period: true
---

# Problem

Process the string character by character as instructed. Give only the result.

# Test Cases

## case_1
Reverse the string "pneumonoultramicroscopicsilicovolcanoconiosis" and give the first 10 characters.
-->
sisoinocon

## case_2
Take the string "ABCDEFGHIJKLMNOPQRSTUVWXYZ". What is every 3rd character starting from position 1?
-->
ADGJMPSVY

## case_3
In the word "mississippi", replace every 's' with 'z'. What is the result?
-->
mizzizzippi

## case_4
Interleave the strings "ABCD" and "1234" character by character. What is the result?
-->
A1B2C3D4

## case_5
Take the string "Hello, World!" and shift each letter (not punctuation/space) forward by 1 in the alphabet (z wraps to a). What is the result?
-->
Ifmmp, Xpsme!

## case_6
Count the number of lowercase letters in: "ThE QuIcK BrOwN FoX"
-->
6

## case_7
What is the string "racecar" with characters at even positions (0,2,4,6) uppercased?
-->
RaCeCaR

## case_8
Remove all duplicate characters from "programming" keeping only the first occurrence.
-->
progamin

## case_9
What is the string formed by taking the last character of each word in "The quick brown fox jumps over"?
-->
eknxsr
