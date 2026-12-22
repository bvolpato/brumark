---
name: Expert XL Checksum Formatting Pipeline B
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
  "chunk": 9,
  "offset": 19,
  "text": "Y137abc5b65Y/eea55 3_Y_ -43d1a3cf_::a/30_ba-556Z1-7X: 14bc4d/0f85f8e71Zc3515cYXfa_79bY96b5dX2f//:bX6/-_5f8Yc7d457bc-2_Y9Z _8 -b_8d-Z9/Xa20a28Y4 3ecee21d6:-c/94Z640dae20f/5 1c62Xac_ _ cdY42e4-Xa19_9a683:Z_d92_bY9"
}
```
-->
HZ5PPM1YWNKC5QS88BSNAIA3UA854MJM0V0PL1YTFDB7UUB5A3UP71OREFYTUAFY5TPFZ2KHKC1SKM97MPP82MTQ6U3ONB7PVMD97ICJ5URIK0VUUHH0WWAG01TF5UXKBB3WUO6220QAAUZICZXSLJG9MMGE11TLB0RH|4940

## case_2
Process this input:
```json
{
  "chunk": 10,
  "offset": 20,
  "text": "a20fXad- 3X-ZXY87Z_8Z6:6f4/0d:197 1c_:4c887_f :74d7380d7XYa_1--64e2_-4_035dZd:X0cd7fec_48157ece4Z785d720_Z150_X_dY:Z:-2/722:c6 1 abZ_XX01162dYX28Xd6 aY8X51_03c2359: 9Y316Z:2/d5Zde4726b203c7c-86e6274f4Z558c2f2e/4 -:c_2 2fbe8c1dXX"
}
```
-->
VOXEI76WT925QTAGWZOE7USWEAYVWHC9XVF502QFD36YDCDVLL94SWPE5X0KA41MQ9E33GK7VPXFC0TLB4Z4WGEDWPNB1T1EA8XOIDBAVRJ425WRD4TTIJE8TSK1R0FM7YOLCH0VJL2UXWCD1YXHDEZTMJ45NMH27NKO81NP9A4NFA103T9KYTU|7126

## case_3
Process this input:
```json
{
  "chunk": 7,
  "offset": 21,
  "text": "Z1 f7Xe1f: 460XY-/ /9519Y-6cd 10eXe2a9f6593/YYf-9Yc_b/3_1XZc9:e- 64YZ292Xc:643b:3c:e3:Y 2:83aY7Za/f5Ycd:545 /7fc7Xe5e6d3Z2/Xa7/96 bY13-e58:abcfZ X292e_0 -:Z67d2_bd:97c97c82Y2f0a-_ea  /d18a:aXc0369a90-5e3-1  0XfYZ6/8_351/eeb7a0-9e49Z8f:0XZb5f6fbf"
}
```
-->
YNK46PO5WS0M69X0O8B1YUN30RPG2U4FB504OCE80QG6BPVOF16WTI19PEBA7VQMA52TDH4WICJ00MA5E4WOF57PG6C0WNJZXNKN9AUW8B95QH934WBBE2KL5AWUH648ZJK5ZUT755RH9834SO4VSNOIX10C532RLNA4PU6GVPUM9UYJGDVNJI9DSYADETK|9601
