---
name: Algorithmic Complexity Analysis - Hard
description: Determine time and space complexity of less obvious code snippets
type: qa
weight: 2.0
---

# Problem

Analyze each code snippet and answer with the requested Big-O complexity. If both time and space are requested, include both in one line.

# Test Cases

## case_1
```python
seen = set()
left = 0
best = 0
for right, ch in enumerate(s):
    while ch in seen:
        seen.remove(s[left])
        left += 1
    seen.add(ch)
    best = max(best, right - left + 1)
```
The string `s` has length n. What are the time complexity and extra space complexity?
-->
Time O(n), space O(n)
Time: O(n), Space: O(n)
O(n) time, O(n) space
O(n) time, O(k) space
Time O(n), space O(k)
O(n) time, O(min(n, |Σ|)) space
Time O(n), space O(min(n, |Σ|))
O(n), O(n)
O(n), O(k)
O(n), O(min(n, |Σ|))

## case_2
```python
def dfs(start, graph):
    seen = set()
    stack = [start]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        for nxt in graph[node]:
            stack.append(nxt)
    return seen
```
The graph uses adjacency lists with V vertices and E edges. Include the explicit stack, which may contain duplicate queued neighbors before they are popped. What are the time complexity and extra space complexity?
-->
Time O(V+E), space O(V+E)
Time: O(V+E), Space: O(V+E)
O(V+E) time, O(V+E) space
Time O(V + E), space O(V + E)
O(V+E), O(V+E)
O(V + E), O(V + E)

## case_3
```python
from functools import lru_cache

def lcs(a, b):
    @lru_cache(None)
    def dp(i, j):
        if i == len(a) or j == len(b):
            return 0
        if a[i] == b[j]:
            return 1 + dp(i + 1, j + 1)
        return max(dp(i + 1, j), dp(i, j + 1))
    return dp(0, 0)
```
Let m = len(a) and n = len(b). What are the time complexity and memo/cache space complexity?
-->
Time O(mn), space O(mn)
Time: O(mn), Space: O(mn)
O(mn) time, O(mn) space
Time O(m*n), space O(m*n)
O(mn), O(mn)
O(m * n), O(m * n)

## case_4
```python
def subsets(nums):
    result = [[]]
    for x in nums:
        result += [curr + [x] for curr in result]
    return result
```
The list `nums` has length n. Including returned output, what are the time complexity and space complexity?
-->
Time O(n*2^n), space O(n*2^n)
Time: O(n*2^n), Space: O(n*2^n)
O(n*2^n) time, O(n*2^n) space
Time O(n 2^n), space O(n 2^n)
O(n*2^n), O(n*2^n)
O(n 2^n), O(n 2^n)

## case_5
```python
from collections import Counter
import heapq

def top_k(nums, k):
    heap = []
    for value, count in Counter(nums).items():
        heapq.heappush(heap, (count, value))
        if len(heap) > k:
            heapq.heappop(heap)
    return [value for count, value in heap]
```
The input has n items and u unique values. What are the time complexity and extra space complexity?
-->
Time O(n + u log k), space O(u+k)
Time: O(n + u log k), Space: O(u+k)
O(n + u log k) time, O(u+k) space
Time O(n+u log k), space O(u+k)
O(n + u log k) time, O(u) space
Time O(n + u log k), space O(u)
O(n + u log k), O(u+k)
O(n + u log k), O(u)
O(n + u*log(min(k,u)+1)) time, O(u + min(k,u)) space
Time O(n + u*log(min(k,u)+1)), space O(u + min(k,u))
O(n + u log(min(k,u))) time, O(u + min(k,u)) extra space
O(n+u log(min(k,u)+1)) time, O(u) extra space
O(n + u log(k + 1)) time, O(u + k) extra space

## case_6
```python
for mid in range(n):
    for src in range(n):
        for dst in range(n):
            dist[src][dst] = min(dist[src][dst], dist[src][mid] + dist[mid][dst])
```
The matrix `dist` is updated in place. What are the time complexity and extra space complexity?
-->
Time O(n^3), space O(1)
Time: O(n^3), Space: O(1)
O(n^3) time, O(1) space
O(n^3), O(1)

## case_7
```python
i = 1
while i < n:
    for j in range(i):
        print(i, j)
    i *= 2
```
What are the time complexity and extra space complexity?
-->
Time O(n), space O(1)
Time: O(n), Space: O(1)
O(n) time, O(1) space
O(n), O(1)

## case_8
```python
def walk(root):
    stack = [root]
    out = []
    while stack:
        node = stack.pop()
        if not node:
            continue
        out.append(node.value)
        stack.append(node.left)
        stack.append(node.right)
    return out
```
The binary tree has n nodes. Including the returned list, what are the time complexity and space complexity?
-->
Time O(n), space O(n)
Time: O(n), Space: O(n)
O(n) time, O(n) space
O(n), O(n)
