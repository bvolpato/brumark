---
name: Advanced Python Evaluation Order
description: Predict deterministic Python output involving deferred execution and mutation
type: qa
weight: 10.0
metadata:
  optional_period: true
---

# Problem

For each Python 3 snippet, output exactly what it prints on its single output line.

# Test Cases

## case_1
```python
def f(x, acc=[]):
    acc.append(x)
    return sum(acc)

print(f(2), f(3), f(1, []), f(4))
```
-->
2 5 1 9

## case_2
```python
data = [1, 2, 3]
g = (x * len(data) for x in data)
data.append(4)
print(list(g))
```
-->
[4, 8, 12, 16]

## case_3
```python
def outer():
    funcs = []
    for i in range(3):
        funcs.append(lambda x=i: x + i)
    return [f() for f in funcs]

print(outer())
```
-->
[2, 3, 4]

## case_4
```python
def f():
    try:
        yield 1
        return 2
    finally:
        print("F", end=" ")

g = f()
print(next(g), end=" ")
try:
    next(g)
except StopIteration as e:
    print(e.value)
```
-->
1 F 2

## case_5
```python
x = 10
vals = [(x := x + i) for i in range(3)]
print(vals, x)
```
-->
[10, 11, 13] 13
