---
name: Negation and Constraint Following
description: Tests whether LLMs can follow negative instructions and complex constraint combinations
type: qa
weight: 10.0
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_accuracy_threshold: 0.8
  judge_task: "Check that the response follows all stated constraints including negations and format requirements precisely. Whitespace after commas in comma-separated lists is not significant."
---

# Problem

Follow each instruction precisely, especially negative constraints (what NOT to do). Output only the answer.

# Test Cases

## case_1
From `banana, kiwi, lemon, plum, fig, pear, lime, melon, olive`, select every fruit whose name does NOT contain `a`, does NOT repeat any letter, and has exactly 4 letters. Sort alphabetically and separate with commas.
-->
lime, plum

## case_2
From `Idaho, Iowa, Kansas, Maine, Ohio, Oregon, Texas, Utah`, select every US state that does NOT border an ocean or the Gulf of Mexico, does NOT contain the letter `e`, and has exactly 4 letters. Sort alphabetically and separate with commas.
-->
Iowa, Ohio, Utah

## case_3
From `bright, coding, friend, during, little, flight, sprint, rhythm`, select every 6-letter word that does NOT repeat any letter and does NOT contain `a` or `e`. Sort alphabetically and separate with commas.
-->
bright, coding, during, flight, sprint

## case_4
From `53, 59, 61, 67, 71, 73, 79, 83, 89, 97`, select every prime number that is NOT below 60 and does NOT contain digit `7`. Sort ascending and separate with commas.
-->
61, 83, 89

## case_5
From `Indonesia, Japan, Mongolia, Nepal, Pakistan, Philippines, Thailand, Turkey, Yemen`, select every country that does NOT share a land border with China and whose English name does NOT contain `a`. Sort alphabetically and separate with commas.
-->
Philippines, Turkey, Yemen

## case_6
From `49, 51, 53, 55, 57, 59, 61, 63, 65, 67, 71, 75, 77, 81, 83, 85, 87, 89, 91, 95, 97, 101, 105, 109, 113, 119`, select every number that is NOT divisible by 2, 3, or 5. Sort ascending and separate with commas.
-->
49, 53, 59, 61, 67, 71, 77, 83, 89, 91, 97, 101, 109, 113, 119

## case_7
From `abstemious, authorized, education, facetious, sequoia, tenacious`, select every word that contains each vowel `a, e, i, o, u` exactly once and does NOT repeat any consonant. Sort alphabetically and separate with commas.
-->
authorized, education, facetious, sequoia, tenacious

## case_8
From `_admin, api3, cache_v2, report, stable-id, temp_tmp, worker`, select every identifier that does NOT start with `_`, does NOT contain a digit, and does NOT end with `_tmp`. Sort alphabetically and separate with commas.
-->
report, stable-id, worker

## case_9
From `crypt, little, myth, queue, rhythm, sky`, select every word with at least 4 letters that does NOT contain any vowel from `a, e, i, o, u` and does NOT repeat any letter. Sort alphabetically and separate with commas.
-->
crypt, myth

## case_10
From `blacked, checked, claimed, climbed, defaced, glimmer`, select every 7-letter word that does NOT repeat any letter and does NOT use any letter after `m` in the alphabet. Sort alphabetically and separate with commas.
-->
blacked, claimed, climbed

## case_11
From `Carbon (C), Gold (Au), Iron (Fe), Lead (Pb), Oxygen (O), Silver (Ag), Sodium (Na)`, select every element whose symbol does NOT start with the same letter as its English name. List element names alphabetically, separated with commas.
-->
Gold, Iron, Lead, Silver, Sodium

## case_12
From `Belgium, Benin, Mexico, Niger, Peru, Togo, Turkey, Yemen`, select every country whose English name does NOT contain `a` and does NOT repeat any letter. Sort alphabetically and separate with commas.
-->
Belgium, Mexico, Niger, Peru, Turkey
