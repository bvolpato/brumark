---
name: Multi-Hop Reasoning
description: Questions requiring chaining 2-4 facts or steps to reach the answer
type: qa
weight: 4
metadata:
  scoring: judge
  judge_threshold: 0.6
  judge_task: "Chain multiple facts or reasoning steps together to reach the correct conclusion"
---

# Problem

Each question requires combining multiple pieces of information. Output only the final answer.

# Test Cases

## case_1
Alice is Bob's mother. Bob is Carol's father. Carol is Dana's mother. What is Alice's relationship to Dana?
-->
Great-grandmother

## case_2
Product A costs $80. Product B costs 25% more than A. Product C costs 15% less than B. Product D costs 8% more than C. How much does D cost?
-->
$91.80

## case_3
Four checkpoints are evenly spaced along a 315-km route. A vehicle reaches checkpoint 1 after 45 km and checkpoint 4 at 315 km. How many kilometers apart are adjacent checkpoints?
-->
90

## case_4
A train leaves City A at 8:00 AM traveling 72 mph toward City B, 528 miles away. Another train leaves City B at 9:30 AM traveling 96 mph toward City A. At what time do they meet?
-->
12:00 PM

## case_5
Tom earns $7200. Mary earns $2800 more than Tom. John earns 1.5 times Mary's income. Lisa earns $3200 less than John. What is their total income?
-->
$44000

## case_6
A league has 12 teams. Each pair plays once, then the top 8 teams play a single-elimination tournament. How many games are played across the league stage and playoffs?
-->
73

## case_7
A bacteria colony has 125 cells at noon and triples each hour for 4 hours. Then 20% of cells are removed. How many cells remain?
-->
8100

## case_8
Alice is older than Bob. Carol is younger than Dave. Dave is younger than Bob. Eve is older than Alice. Frank is younger than Carol. Who is youngest?
-->
Frank

## case_9
A book has 480 pages. You read 35 pages per day for the first 6 days, then 45 pages per day afterward. On which day do you finish?
-->
12

## case_10
Package A directly depends on B and C. B depends on D and E. C depends on E and F. D depends on G. E has no dependencies. F depends on G and H. G and H have no dependencies. List all direct and transitive dependencies of A alphabetically.
-->
B, C, D, E, F, G, H

## case_11
A robot climbs 9 meters each day and slips 4 meters each night, except it stops slipping once it reaches the top. On which day does it reach the top of a 53-meter shaft?
-->
10

## case_12
A store applies a 12% discount to a $160 order, then an additional 7% member discount to the discounted subtotal. What is the final price rounded to the nearest cent?
-->
$130.94
