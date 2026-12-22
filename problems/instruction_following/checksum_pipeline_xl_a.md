---
name: Expert XL Checksum Formatting Pipeline A
description: Apply exact transformations to longer alphanumeric streams
type: qa
weight: 30.0
---

# Problem

Uppercase text and remove non-alphanumeric characters. For each remaining char at zero-based index i, locate char in `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`, shift index by `offset + 7*i` modulo 36, and encode. Split encoded text into chunks of `chunk` chars, reverse chunk order, then reverse chars within each chunk. Checksum is sum of `(one-based index * base36 value)` modulo 10007 over transformed text. Return `TRANSFORMED|NNNN` with four-digit checksum.

# Test Cases

## case_1
Process this input:
```json
{
  "chunk": 8,
  "offset": 16,
  "text": "b1Zb40 5:b3-_50X60d_ 5c8c /598Y120fe2bc-8__4Z-86/X5e5c_ 1e-Z268ZZ2Y264X64198b0X3Z135e-b /ce8d44dd//38459 3/:bbX3cfbbY5bd8_cdddf2b0fc-eb1222a/4f12b-2 ac-8c75Y89f3-1_aZ6d-X9c6/1 c-c5e1c9d44f"
}
```
-->
8QJLA6OUEE7PNMCT2OAEYTYLDWWRPEB2NP918QPA3WORNEAOSCI92VNCA1OAG96WG3A3ONC41PSL5Y0ONE62MD4VSFBF5ZKGBVVQF41RKMD2S0GK68SDFAUSPMEY3XB6YORLAAZWIJZYIEC34RFCCTOR|7446

## case_2
Process this input:
```json
{
  "chunk": 9,
  "offset": 17,
  "text": "Yb/d-Zcf_/452X-7c9 9Z9/_dZ80-baZ-f-fadY9ff- 4-b4_:f93e/e:eX4cfdZcYe/- ba7_Y-1X/Z2fZ9995:f0f7-a0 Z6-7/a:7e961e Z8f7__41-87098c-8Xb:f:eb0XY4a4fa8X9-6c4a1/X:YZ-_9aZ2-752Y7Z-84YeafZ55/16 5X _becd249aZ3-4617-a6"
}
```
-->
LI8VTKC15XLCG83T893ROH4D1YBA7RSC950OEIATLDACZ0NJ04ZXFE1OGCGC6VAEB0UEE8UQMN9T1HFB9VRH9VPSIJX5OLE7QZF5WTJLHB7KR7E9ZK6G92KJI00MQJ6OWMKDQUO67RYN692YM53ZRVL18ZF|1316

## case_3
Process this input:
```json
{
  "chunk": 10,
  "offset": 18,
  "text": "-e4 e6b- 8c/:9008:e57Ya:5aZdb - ee79f5Ye/385eY740_3 e:65bdY0ffX789Za0/Z_3ccYb47616d95badd7187e::d/0-05-XZ_49Ze2 f-18/XY9cX 1db92X2dbY:Xee7b5c1b3eX697-YY33e05- c1cY/Xd_2Y/3/42bX8b0dd3Y/4:X4 02cfcbf:Y471 ea _Ze6a1b/84c_d_YZ4"
}
```
-->
UIAIAVSO79YZDHEUTJ6G5ZVL4VSEE1Z2VBF5NUE91PMQ3X4MQC07PI6Z1WM6GYZIM87WWP1V1WE200VQ7W4UC48U1HM03RF67VOUOA4QPOH71OLI4SQKAAQXQAZTWEH91KVO2T1SF9ASIFBV4OK8CPPSF66ZPKZ3RP68Z1O9240PL9ATW|3036
