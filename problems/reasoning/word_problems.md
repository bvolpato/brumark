---
name: Word Problems
description: Solve complex word problems requiring mathematical reasoning and problem-solving
type: qa
weight: 1
---

# Problem

Solve the following word problems. Output only the final answer.

# Test Cases

## case_1
A store sells apples for $2 per pound and oranges for $3 per pound. If you buy 5 pounds of apples and 3 pounds of oranges, and you have a 10% discount coupon, what is your total cost?
-->
$17.10
17.10
$17.1
(5 * $2 + 3 * $3) * 0.9 = $17.10

## case_2
A rectangular garden is 20 feet long and 15 feet wide. If you want to build a fence around it with posts every 5 feet, how many posts do you need?
-->
14 posts
14
Perimeter is 70 feet, posts every 5 feet = 14 posts

## case_3
A car travels 240 miles in 4 hours. If it maintains the same speed, how long will it take to travel 360 miles?
-->
6 hours
6 hrs
6
360 miles / (240 miles / 4 hours) = 6 hours

## case_4
A recipe calls for 2 cups of flour to make 12 cookies. How many cups of flour are needed to make 30 cookies?
-->
5 cups
5
2 cups / 12 cookies * 30 cookies = 5 cups

## case_5
A company has 120 employees. 40% are in engineering, 30% are in sales, and the rest are in support. How many employees are in support?
-->
36 employees
36
120 * (1 - 0.4 - 0.3) = 36

## case_6
A train travels at 60 mph for 2 hours, then at 80 mph for 1.5 hours. What is the average speed for the entire trip? An exact fraction or a decimal rounded to two places is acceptable.
-->
68.57 mph
68.57
(60*2 + 80*1.5) / (2 + 1.5) = 240 / 3.5 = 68.57 mph
{{num:68.57142857142857 | round:2}} (mph|miles per hour)?
68 4/7 mph
68 4/7
480/7 mph
480/7

## case_7
A store marks up items by 40% of the cost. If an item sells for $70, what was the original cost?
-->
$50
50
$70 / 1.4 = $50

## case_8
A swimming pool can be filled by Pipe A in 6 hours and by Pipe B in 4 hours. If both pipes are opened together, how long will it take to fill the pool?
-->
2.4 hours
2.4 hrs
2 hours 24 minutes
144 minutes
12/5 hours
1 / (1/6 + 1/4) = 1 / (5/12) = 12/5 = 2.4 hours

## case_9
A rectangle's length is 3 times its width. If the perimeter is 48 feet, what are the dimensions?
-->
Length: 18 feet, Width: 6 feet
18 feet by 6 feet
18 ft x 6 ft
2(3w + w) = 48, so w = 6, l = 18
18 ft by 6 ft
6 feet by 18 feet
6 ft by 18 ft

## case_10
A student scored 85, 90, 78, and 92 on four tests. What score does the student need on the fifth test to have an average of 88?
-->
95
ninety-five
(85 + 90 + 78 + 92 + x) / 5 = 88, so x = 95
