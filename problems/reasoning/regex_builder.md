---
name: Regex Builder
description: Write regular expressions matching given specifications
type: qa
weight: 4
metadata:
  scoring: regex
---

# Problem

Write a Python-compatible regular expression (regex pattern string) that matches the given specification. Output only the regex pattern, without delimiters or flags.

# Test Cases

## case_1
Write a regex that matches lowercase slug identifiers. A slug starts with a lowercase letter and contains lowercase letters, digits, or single hyphens between non-empty segments. It must not start or end with a hyphen or contain consecutive hyphens.
-->
^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$

## case_2
Write a regex that matches signed or unsigned decimal numbers with a mandatory decimal point. Underscores may appear only singly between digits. Examples: "-12_345.6_7" and "+0.25" match; "1_.0", "1__0.5", and ".5" do not.
-->
^[+-]?\d(?:_?\d)*\.\d(?:_?\d)*$

## case_3
Write a regex that matches UTC timestamps in the exact format YYYY-MM-DDTHH:MM:SSZ. Restrict month to 01-12, day to 01-31, hour to 00-23, and minute and second to 00-59. Calendar-specific month lengths do not need validation.
-->
^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\dZ$

## case_4
Write a regex that matches exactly 12-character alphanumeric strings containing exactly two uppercase letters and exactly three digits. Every remaining character must be lowercase.
-->
^(?=(?:[^A-Z]*[A-Z]){2}[^A-Z]*$)(?=(?:\D*\d){3}\D*$)[A-Za-z0-9]{12}$

## case_5
Write a regex that matches a lowercase word repeated exactly twice with one or more whitespace characters between copies. Both copies must be identical.
-->
^([a-z]+)\s+\1$

## case_6
Write a regex that matches a palindrome of exactly 7 lowercase letters.
-->
^([a-z])([a-z])([a-z])[a-z]\3\2\1$

## case_7
Write a regex that matches valid IPv4 addresses with decimal octets from 0 through 255. Leading zeroes are forbidden except for the octet "0".
-->
^(?:(?:0|[1-9]\d?|1\d{2}|2[0-4]\d|25[0-5])\.){3}(?:0|[1-9]\d?|1\d{2}|2[0-4]\d|25[0-5])$

## case_8
Write a regex that matches a double-quoted string. Inside the quotes, ordinary characters other than backslash and quote are allowed. A backslash may escape any following character. Empty quoted strings are valid; unclosed quotes or a trailing unescaped backslash are invalid.
-->
^"(?:[^"\\]|\\.)*"$
