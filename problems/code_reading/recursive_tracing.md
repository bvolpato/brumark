---
name: Recursive Code Tracing
description: Trace through recursive functions and complex state mutations
type: qa
weight: 3
---

# Problem

Trace through each code snippet and determine the exact output. Output ONLY the result.

# Test Cases

## case_1
```python
def f(n):
    if n <= 1:
        return n + 1
    return f(n - 1) + 2 * f(n - 2)

print(f(8))
```
-->
256

## case_2
```python
def weave(text):
    if len(text) <= 2:
        return text[::-1]
    return text[-1] + weave(text[1:-1]) + text[0]

print(weave("abcdefg"))
```
-->
gfedcba

## case_3
```python
def mutate(values, depth):
    if depth == 0:
        return sum(values)
    values[depth % len(values)] += depth
    return mutate(values, depth - 1) + values[0]

items = [1, 2, 3]
print(mutate(items, 5), items)
```
-->
41 [4, 7, 10]

## case_4
```python
calls = 0
def f(n, memo={}):
    global calls
    calls += 1
    if n in memo:
        return memo[n]
    if n < 2:
        return n
    memo[n] = f(n - 1) + f(n - 2)
    return memo[n]

print(f(8), calls)
print(f(9), calls)
```
What are the printed lines, separated by a semicolon?
-->
21 15; 34 18

## case_5
```python
tree = [[0], [1, [2]], [3]]
def flatten(node):
    if not isinstance(node, list):
        return [node]
    return sum((flatten(child) for child in node), [])

print(flatten(tree)[::-1])
```
-->
[3, 2, 1, 0]

## case_6
```python
def collect(value, bucket=[]):
    bucket.append(value)
    if value <= 1:
        return list(bucket)
    return collect(value // 2)

print(collect(20))
print(collect(3))
```
What are the printed lines, separated by a semicolon?
-->
[20, 10, 5, 2, 1]; [20, 10, 5, 2, 1, 3, 1]

## case_7
```python
def make(step):
    total = 0
    def advance(count):
        nonlocal total
        if count == 0:
            return total
        total += step
        return advance(count - 1)
    return advance

left = make(3)
right = make(5)
print(left(4), right(2), left(3))
```
-->
12 10 21

## case_8
```python
funcs = []
for value in range(4):
    funcs.append(lambda offset=value: value + offset)
print([func() for func in funcs])
```
-->
[3, 4, 5, 6]

## case_9
```python
def walk(node):
    if node is None:
        return []
    value, left, right = node
    return walk(right) + [value] + walk(left)

tree = (4, (2, (1, None, None), (3, None, None)), (6, (5, None, None), (7, None, None)))
print(walk(tree))
```
-->
[7, 6, 5, 4, 3, 2, 1]

## case_10
```python
def count_paths(x, y):
    if x == 0 or y == 0:
        return 1
    return count_paths(x - 1, y) + count_paths(x, y - 1)

print(count_paths(5, 4) - count_paths(2, 2) * count_paths(3, 2))
```
-->
66

## case_11
```python
def fold(values):
    if len(values) == 1:
        return values[0]
    return values[0] - fold(values[1:])

print(fold([20, 7, 4, 9, 2]))
```
-->
10

## case_12
```python
def generate(value):
    if value <= 1:
        yield value
        return
    yield from generate(value - 2)
    yield value
    yield from generate(value - 3)

print(list(generate(6)))
```
-->
[0, 2, -1, 4, 1, 6, 1, 3, 0]
