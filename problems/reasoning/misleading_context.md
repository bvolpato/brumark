---
name: Misleading Context
description: Questions with irrelevant information designed to distract from the correct answer
type: qa
weight: 4
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_task: "Answer correctly while ignoring misleading or irrelevant context"
---

# Problem

Answer each question. Beware of irrelevant or misleading information. Output only the answer.

# Test Cases

## case_1
A warehouse note says shelf B has 91 washers and shelf C has 44 hinges. Shelf A starts with 140 bolts, receives 35 bolts, and discards 12 damaged bolts. How many bolts are on shelf A?
-->
163

## case_2
A shuttle leaves Terminal, visits Elm, Oak, and Pine, skips Cedar because of construction, then returns to Terminal. The route is painted blue and takes 42 minutes. How many distinct intermediate stops did the shuttle actually visit?
-->
3

## case_3
A migration plan estimated 480 rows and allocated 2 GB of memory. The actual import created 527 rows, then 19 duplicate rows were removed and 12 correction rows were appended. How many rows remain?
-->
520

## case_4
A courier starts at coordinate (3, -2), carrying a green package worth $80. The courier walks 5 blocks north, 4 blocks west, and 2 blocks south. What is the Manhattan distance from the starting coordinate?
-->
7

## case_5
A webinar starts Tuesday at 23:40 UTC. The host uses a red microphone and schedules a 95-minute session. On which weekday and at what UTC time does it end?
-->
Wednesday 01:15 UTC

## case_6
A bin contains 17 pears and 40 apples. Move all but 6 pears to a cooler, then add 4 pears to the bin. The apples never move. How many pears are now in the bin?
-->
10

## case_7
A dataset contains 240 records. Assign 80 records to training and 35 of the remaining records to validation. The model name is cobalt-7 and the export uses JSON. How many records remain for testing?
-->
125

## case_8
A service starts with 12 healthy serving replicas. Three enter draining state. Two different serving replicas fail. One of those failed replicas is repaired and returns to serving. The dashboard refreshes every 30 seconds. How many replicas are serving now?
-->
8

## case_9
A fair coin is minted in 2024 and tossed five times onto a wooden table. How many possible H/T sequences contain exactly two heads?
-->
10

## case_10
A file contains 240 lines and has a 3 KB archive copy. Delete lines 80 through 119 inclusive from the live file, then append 17 new lines. How many lines are in the live file?
-->
217

## case_11
An incident log has 200 events. 70 carry tag alpha, 55 carry tag beta, and 22 carry both tags. The incident lasted 31 minutes. How many events carry neither tag?
-->
97

## case_12
A project budget is $250,000. It has spent $83,500 and reserves 15% of the original approved budget for launch. A canceled meeting lasted 45 minutes. How much budget remains available outside the reserve?
-->
$129,000
