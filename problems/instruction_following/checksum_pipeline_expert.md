---
name: Expert Checksum Formatting Pipeline
description: Apply exact alphanumeric transformation and checksum rules
type: qa
weight: 15.0
---

# Problem

Uppercase text and remove non-alphanumeric characters. For each remaining char at zero-based index i, locate char in `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ`, shift index by `offset + 7*i` modulo 36, and encode. Split encoded text into chunks of `chunk` chars, reverse chunk order, then reverse chars within each chunk. Checksum is sum of `(one-based index * base36 value)` modulo 10007 over transformed text. Return `TRANSFORMED|NNNN` with four-digit checksum.

# Test Cases

## case_1
Process this input:
```json
{
  "chunk": 5,
  "offset": 7,
  "text": "f_Z1-24acd0cab70eZ9/YXY2Yd:Y25fa032/X77633-f/e1_c/bY1ea_429baY/Z-cYc-51b2e"
}
```
-->
9QSB88NUA271SE985LBHBTZTA3ZTM53XNQO7XMU85UMGK3BQQNFARXPG3UMDM|5807

## case_2
Process this input:
```json
{
  "chunk": 6,
  "offset": 8,
  "text": "519b3 c12_dea04-928dYa/0-3YX2/11Y5c1e0:0fZb1 35:0e4ZZ:Y471XZaaeX/6X4:bX7Y953X__5d"
}
```
-->
F0LKFCUWFM8UWGQF8QHED3QKDBETRI9CT2G9GW0M84XRF97X0HPD00ODGD5NFJ34VGD|4606

## case_3
Process this input:
```json
{
  "chunk": 7,
  "offset": 9,
  "text": " 5a5cf-f7Zc-3dfZ/3d1Z 957Y-Z35:Z536f52:9a8_8aZcY:b3/:51-7/Z/a-d:2:1_ 6XYe::426261eea671f"
}
```
-->
BQPHEB4KI74TOR4WYMGKASTGD45LS8C3WRJ514OE9WVMB35WTC7CVKTK35LMNG6SQE|8183

## case_4
Process this input:
```json
{
  "chunk": 5,
  "offset": 10,
  "text": "0X976e--Y72579/38XY1702X:XX54Z_9bc2ccb2a3X 2120_:e:a4 -6342aZ:: 3c _41/Xbfd27//-:770Zfe8c_46/d:"
}
```
-->
9VMNCB5ICC5YMQLAPMIJ3SWHC40RQN2XPJ766RTNGZ2UL42WHA31SSF5X1POF6WUEN82XEA|3715

## case_5
Process this input:
```json
{
  "chunk": 6,
  "offset": 11,
  "text": "X:1Z4  Z4Z456-7:fd46ZfX-3b_e0f9697a-b9Z6Z9b/1_4_Z-/3 67:e e3Zbc20 6524Zf-0f550f7_Y5Z/bccd00_6-61X 96-f"
}
```
-->
P95MJHAXQWOH9QPBDESQJM08LJA60NILDURVOA2SHF58ZII472UKF510ELBWJU77Y0VG80SGE20OJ8|6765
