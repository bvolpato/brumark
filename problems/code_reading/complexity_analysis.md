---
name: Algorithmic Complexity Analysis - Simple
description: Determine time and space complexity of straightforward code snippets
type: qa
weight: 1.0
---

# Problem

Analyze each code snippet and answer with the requested Big-O complexity. If both time and space are requested, include both in one line.

# Test Cases

## case_1
```python
total = 0
for x in nums:
    total += x
return total
```
The list `nums` has length n. What are the time complexity and extra space complexity?
-->
Time O(n), space O(1)
Time: O(n), Space: O(1)
O(n) time, O(1) space

## case_2
```python
for i in range(n):
    for j in range(n):
        print(i, j)
```
What are the time complexity and extra space complexity?
-->
Time O(n^2), space O(1)
Time: O(n^2), Space: O(1)
O(n^2) time, O(1) space

## case_3
```python
def binary_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
```
The sorted array has length n. What are the time complexity and extra space complexity?
-->
Time O(log n), space O(1)
Time: O(log n), Space: O(1)
O(log n) time, O(1) space
Time O(log(n)), space O(1)

## case_4
```python
def squares(nums):
    return [x * x for x in nums]
```
The list `nums` has length n. What are the time complexity and output space complexity?
-->
Time O(n), space O(n)
Time: O(n), Space: O(n)
O(n) time, O(n) space

## case_5
```python
counts = {}
for item in items:
    counts[item] = counts.get(item, 0) + 1
```
The list `items` has length n. Assuming average O(1) dictionary access, what are the expected time complexity and extra space complexity?
-->
Time O(n), space O(n)
Time: O(n), Space: O(n)
O(n) time, O(n) space

## case_6
```python
def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)
```
What are the time complexity and call-stack space complexity?
-->
Time O(n), space O(n)
Time: O(n), Space: O(n)
O(n) time, O(n) space
