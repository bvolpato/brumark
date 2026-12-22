---
name: Expert Toroidal Cellular Automaton
description: Simulate wrapped cellular automaton generations
type: qa
weight: 15.0
metadata:
  scoring: exact
---

# Problem

Simulate Conway Life for given rounds on toroidal grid: all edges wrap. Live cell survives with 2 or 3 live neighbors; dead cell becomes live with exactly 3. Return final rows joined by `/`, then `|live=N`.

# Test Cases

## case_1
Process this input:
```json
{
  "rounds": 7,
  "rows": [
    "111010011",
    "110011001",
    "110101101",
    "110101001",
    "101111100",
    "011001110",
    "110000011",
    "101101011",
    "101110101"
  ]
}
```
-->
000000000/000000000/000000000/000000000/000000000/000011000/000011000/000000000/000000000|live=4

## case_2
Process this input:
```json
{
  "rounds": 8,
  "rows": [
    "010001101",
    "010110011",
    "110110010",
    "000010101",
    "011001111",
    "011111101",
    "001110100",
    "100111111",
    "100001001"
  ]
}
```
-->
000000000/000000000/110000010/100000011/100000010/000000001/000000000/000000000/000000000|live=9

## case_3
Process this input:
```json
{
  "rounds": 9,
  "rows": [
    "101011001",
    "100101001",
    "100011100",
    "000001101",
    "111111011",
    "011101111",
    "011000100",
    "100101101",
    "010011010"
  ]
}
```
-->
000000000/000000000/000000000/000000000/000000000/000000000/000000000/000000000/000000000|live=0

## case_4
Process this input:
```json
{
  "rounds": 10,
  "rows": [
    "101000001",
    "100110100",
    "111001011",
    "111101010",
    "110001101",
    "100100000",
    "110111101",
    "101011100",
    "101101010"
  ]
}
```
-->
000000010/000000000/000000000/000000000/000011000/001110000/000000000/000000011/100000001|live=10
