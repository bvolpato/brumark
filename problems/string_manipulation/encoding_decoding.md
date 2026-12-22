---
name: Encoding and Decoding
description: Encode and decode strings using cipher, Base64, hexadecimal, ASCII, and Morse transformations
type: qa
weight: 3
---

# Problem

Perform the requested encoding or decoding operation. Output ONLY the result.

# Test Cases

## case_1
Apply ROT13 to "Stateful checks catch subtle bugs".
-->
Fgngrshy purpxf pngpu fhogyr ohtf

## case_2
Apply a Caesar cipher with shift 11 to "Layered Signals". Preserve case and spaces.
-->
Wljpcpo Dtrylwd

## case_3
Decode "XLMXZHW KXOB" using a Caesar cipher with shift 19.
-->
ESTEGOD REVI

## case_4
Apply the Atbash cipher to "Observability Wins". Preserve case and spaces.
-->
Lyhviezyrorgb Drmh

## case_5
Encode "trace-id:9472" using standard Base64.
-->
dHJhY2UtaWQ6OTQ3Mg==

## case_6
Decode the Base64 string "cHJlY2lzZSByZWFzb25pbmc=".
-->
precise reasoning

## case_7
Decode hexadecimal "63616368652d6b6579" as ASCII text.
-->
cache-key

## case_8
For each ASCII character in "agent", XOR its decimal code with 23. Output space-separated decimal results.
-->
118 112 114 121 99

## case_9
Replace each vowel in "Sequential Audit" using the cycle a->e, e->i, i->o, o->u, u->a. Preserve case.
-->
Siqaintoel Eadot

## case_10
Convert "DEBUG" to Morse code with spaces between encoded letters.
-->
-.. . -... ..- --.
