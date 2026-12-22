---
name: Cipher Decode
description: Decode messages using various cipher techniques
type: qa
weight: 4
---

# Problem

Decode each message and output only the decoded text.

# Test Cases

## case_1
Decode this Caesar cipher (letters shifted forward by 11): `DELEP ECLNVTYR`
-->
STATE TRACKING

## case_2
Decode this ROT13 cipher: `Pbzcyrk ernfbavat jvaf`
-->
Complex reasoning wins

## case_3
Decode this Atbash cipher (A maps to Z, B maps to Y, etc.): `YLFMWZIB XZHV`
-->
BOUNDARY CASE

## case_4
The message was encoded by replacing each vowel with the next vowel in cycle `a->e->i->o->u->a`, preserving case. Decode: `Otiretovi Apdeti`
-->
Iterative Update

## case_5
Remove every lowercase `x` separator to decode: `SxExQxUxExNxTxIxAxL`
-->
SEQUENTIAL

## case_6
Decode this Caesar cipher (letters shifted forward by 19): `VEHVD WKBYM`
-->
CLOCK DRIFT

## case_7
The encoder reversed word order and then reversed letters within each word. Decode: `gnicart etats luferac`
-->
careful state tracing

## case_8
Decode this Morse code: `-.. . -... ..- --.`
-->
DEBUG

## case_9
Each letter was shifted forward by its 1-indexed position. Decode: `WGFXTX`
-->
VECTOR

## case_10
Decode using A=1, B=2, ..., Z=26 and `/` as a space: `19-20-1-20-5-/-13-1-3-8-9-14-5`
-->
STATE MACHINE

## case_11
Decode by taking the first letter of each word: `Logic Often Guides Iterative Checks`
-->
LOGIC

## case_12
The encoder reversed plaintext and then shifted each letter forward by 7. Decode: `LAHAVY`
-->
ROTATE
