---
name: Table Data Analysis
description: Read structured tabular data and answer questions about it
type: qa
weight: 2
metadata:
  case_insensitive: true
---

# Problem

Read the data table and answer each question. Output only the answer.

# Test Cases

## case_1
Given this sales data:
| Quarter | Revenue  | Expenses | Refunds |
|---------|----------|----------|---------|
| Q1      | $128,500 | $96,400  | $4,200  |
| Q2      | $154,200 | $112,800 | $6,100  |
| Q3      | $149,750 | $101,300 | $9,700  |
| Q4      | $173,900 | $125,600 | $5,300  |

Which quarter had the highest profit after subtracting both expenses and refunds?
-->
Q4
Q4 had the highest profit
Q4 ($43,000)

## case_2
Given this sales data:
| Quarter | Revenue  | Expenses | Refunds |
|---------|----------|----------|---------|
| Q1      | $128,500 | $96,400  | $4,200  |
| Q2      | $154,200 | $112,800 | $6,100  |
| Q3      | $149,750 | $101,300 | $9,700  |
| Q4      | $173,900 | $125,600 | $5,300  |

What is the total net revenue after refunds across all quarters?
-->
$581,050
581050
$581050

## case_3
Given this student data:
| Student | Math | Science | English | History |
|---------|------|---------|---------|---------|
| Alice   | 91   | 86      | 94      | 89      |
| Bob     | 84   | 93      | 88      | 96      |
| Carol   | 95   | 82      | 90      | 87      |
| Dave    | 89   | 97      | 85      | 91      |
| Eve     | 92   | 90      | 93      | 88      |

Who has the highest average score across all subjects?
-->
Eve
Eve has the highest average

## case_4
Given this student data:
| Student | Math | Science | English | History |
|---------|------|---------|---------|---------|
| Alice   | 91   | 86      | 94      | 89      |
| Bob     | 84   | 93      | 88      | 96      |
| Carol   | 95   | 82      | 90      | 87      |
| Dave    | 89   | 97      | 85      | 91      |
| Eve     | 92   | 90      | 93      | 88      |

What is Bob's average score after dropping his lowest subject score, rounded to two decimal places?
-->
92.33

## case_5
Given this employee data:
| Name   | Department  | Salary   | Years | Bonus |
|--------|-------------|----------|-------|-------|
| Emma   | Engineering | $98,500  | 6     | 8%    |
| Frank  | Sales       | $74,200  | 4     | 12%   |
| Grace  | Engineering | $112,400 | 9     | 10%   |
| Henry  | Sales       | $69,900  | 3     | 15%   |
| Iris   | Marketing   | $83,500  | 5     | 9%    |
| Jules  | Engineering | $104,100 | 7     | 7%    |

What is the average total compensation (salary plus bonus) in Engineering, rounded to the nearest cent?
-->
$113,802.33
113802.33
$113802.33

## case_6
Given this employee data:
| Name   | Department  | Salary   | Years | Bonus |
|--------|-------------|----------|-------|-------|
| Emma   | Engineering | $98,500  | 6     | 8%    |
| Frank  | Sales       | $74,200  | 4     | 12%   |
| Grace  | Engineering | $112,400 | 9     | 10%   |
| Henry  | Sales       | $69,900  | 3     | 15%   |
| Iris   | Marketing   | $83,500  | 5     | 9%    |
| Jules  | Engineering | $104,100 | 7     | 7%    |

Among employees earning less than $100,000, who has worked the most years?
-->
Emma
Emma (6 years)

## case_7
Given this product data:
| Product  | Price  | Units Sold | Rating | Return Rate |
|----------|--------|------------|--------|-------------|
| Widget A | $15.99 | 1320       | 4.6    | 4%          |
| Widget B | $24.99 | 875        | 4.8    | 8%          |
| Widget C | $9.99  | 2430       | 4.1    | 3%          |
| Widget D | $34.99 | 610        | 4.7    | 11%         |

Which product generated the most net revenue after returns (Price × Units Sold × (1 - Return Rate))?
-->
Widget C
Widget C ($23,547.43)

## case_8
Given this product data:
| Product  | Price  | Units Sold | Rating | Return Rate |
|----------|--------|------------|--------|-------------|
| Widget A | $15.99 | 1320       | 4.6    | 4%          |
| Widget B | $24.99 | 875        | 4.8    | 8%          |
| Widget C | $9.99  | 2430       | 4.1    | 3%          |
| Widget D | $34.99 | 610        | 4.7    | 11%         |

How many units were sold by products with a rating of at least 4.5 and a return rate below 10%?
-->
2195
2,195

## case_9
Given this schedule:
| Day       | 9AM-12PM | 1PM-3PM  | 3PM-6PM  |
|-----------|----------|----------|----------|
| Monday    | Meeting  | Free     | Workshop |
| Tuesday   | Free     | Meeting  | Free     |
| Wednesday | Workshop | Free     | Meeting  |
| Thursday  | Free     | Workshop | Free     |
| Friday    | Meeting  | Free     | Free     |

How many total hours are marked "Free" in the entire week?
-->
21
21 hours

## case_10
Given this schedule:
| Day       | 9AM-12PM | 1PM-3PM  | 3PM-6PM  |
|-----------|----------|----------|----------|
| Monday    | Meeting  | Free     | Workshop |
| Tuesday   | Free     | Meeting  | Free     |
| Wednesday | Workshop | Free     | Meeting  |
| Thursday  | Free     | Workshop | Free     |
| Friday    | Meeting  | Free     | Free     |

Which day has no Meeting and at least five hours marked "Free"?
-->
Thursday
