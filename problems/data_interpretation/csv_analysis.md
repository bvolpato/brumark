---
name: CSV Data Analysis
description: Parse and analyze CSV-formatted data to answer questions
type: qa
weight: 2
metadata:
  case_insensitive: true
---

# Problem

Analyze the CSV data and answer each question. Output only the answer.

# Test Cases

## case_1
Given this CSV data:
```
name,department,salary,bonus_pct
"Rao, Alice",Engineering,98500,8
"Smith, Bob",Marketing,74200,12
"Diaz, Carol",Engineering,112400,10
"Ng, Dave",Marketing,69900,15
"Patel, Eve",Sales,83500,9
"Jones, Faye",Engineering,104100,7
```

What is the average total compensation (salary plus bonus) in Engineering, rounded to the nearest cent?
-->
$113,802.33
113802.33
$113802.33

## case_2
Given this CSV data:
```
name,department,salary,bonus_pct
"Rao, Alice",Engineering,98500,8
"Smith, Bob",Marketing,74200,12
"Diaz, Carol",Engineering,112400,10
"Ng, Dave",Marketing,69900,15
"Patel, Eve",Sales,83500,9
"Jones, Faye",Engineering,104100,7
```

Which department has the highest combined total compensation (salary plus bonus)?
-->
Engineering

## case_3
Given this CSV data:
```
product,q1_sales,q2_sales,q3_sales,q4_sales,returns
"Widgets, Pro",1300,1580,1170,1910,110
Gadgets,920,880,1410,1250,85
Gizmos,640,770,560,930,40
Adapters,1150,990,1080,1020,70
```

Which product had the highest net annual sales after returns?
-->
Widgets, Pro
Widgets, Pro (5850)

## case_4
Given this CSV data:
```
product,q1_sales,q2_sales,q3_sales,q4_sales,returns
"Widgets, Pro",1300,1580,1170,1910,110
Gadgets,920,880,1410,1250,85
Gizmos,640,770,560,930,40
Adapters,1150,990,1080,1020,70
```

Which quarter had the highest combined gross sales across all products?
-->
Q4
Q4 (5110)
q4_sales

## case_5
Given this CSV data:
```
city,jan_temp,jul_temp,population
"New York",31,79,8336817
"Los Angeles",57,76,3979576
Chicago,24,78,2693976
Houston,52,85,2320268
Phoenix,54,108,1680992
Denver,30,89,715522
```

Which city has the largest temperature difference between January and July?
-->
Denver
Denver (59 degrees)

## case_6
Given this CSV data:
```
city,jan_temp,jul_temp,population
"New York",31,79,8336817
"Los Angeles",57,76,3979576
Chicago,24,78,2693976
Houston,52,85,2320268
Phoenix,54,108,1680992
Denver,30,89,715522
```

What is the total population of cities with a January temperature of at least 50 and a July temperature of at least 80?
-->
4001260

## case_7
Given this CSV data:
```
student,test1,test2,test3,test4
"Smith, Amy",88,92,85,94
"Jones, Ben",76,81,90,93
"Lee, Cat",95,88,93,91
"Ng, Dan",82,79,84,89
"Rao, Eva",90,94,89,97
```

Which student improved the most from test1 to test4?
-->
Jones, Ben
Jones, Ben (17 point improvement)

## case_8
Given this CSV data:
```
student,test1,test2,test3,test4
"Smith, Amy",88,92,85,94
"Jones, Ben",76,81,90,93
"Lee, Cat",95,88,93,91
"Ng, Dan",82,79,84,89
"Rao, Eva",90,94,89,97
```

What is the combined class average across test2 and test3?
-->
87.5
