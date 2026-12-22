---
name: Expert XL Checksum Formatting Pipeline C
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
  "chunk": 10,
  "offset": 22,
  "text": "a58fa67/a36c/eYa8e7X6c49_Z6aa90eX2Z62c_871/5-5e7Yd-X/c_d:28-:c9:d58_ZX72104c68f826X710d9X_d8 5b4_f46-5Yaf80dd-/X-Y6:-53ZaXY043ec1d140 :6d9YYZX_653- d8cZ-69Xdd2e4e:27_8a/5af:: :db_2: 1-Ydb/9818ac :1b_Xd58_Y1Z36:9bYa79Y39-940e79/00cY8Y3"
}
```
-->
OCFY5MFH88NKIBYMQHDU0RH7WRHKABOVEI90MMGB6KGAC72QEC3VJO7ARVO16WIODBUPJ3YQJNK6TQGL261JD2TLR961VG8HAQRRFWWQHL33QMKX2ZF98RTIHH3UTE3XRP835VWLH6TXP3CQSSC5UTNK30MI6GVXRK9VYMNAUXXKFW5WJ99ZROM8YW|7903

## case_2
Process this input:
```json
{
  "chunk": 7,
  "offset": 23,
  "text": "4b1_/Yd_1806aaZ9f 69_b-Z498X07cb-b2-0/57Z-f8Y_a/caeea cea/_ff40X:53Zc4af9afX6  7aZbf:15de8bf9b401 83--8ce4Y7Z82dY_08Y:_ 10c80Z1eb5a1da:Xa0:130a_10234ff0-8aee:53-Y2af9e41_Z1b41X_-:8f43cZ de82c57592b9d bb088/6cZYef4dc4Y:Z45YY6 Y_Xf3d-7d: 00_Y_:08994e802"
}
```
-->
ZQRQ970SD4ZSYLK38JDEZSSK80Z0UEIANHNA5YJNGB0VFF4ZQQ987ZEK4Y2O63ZZI9403RQEZOMHJC1SDLEWOG713MI914KQM35TSO4VPQN4YORC3BTSCDXWZQF31NFCC32RHG8TIPEVZPH1C0SRF23JGBWSPTMA7YPMF4ZQ7AANOF3Y0TNBXNRL9X2TJL8RVOD01NS625R|5234

## case_3
Process this input:
```json
{
  "chunk": 8,
  "offset": 24,
  "text": "_5fd_dbd0d X4a1c_157f9b/4X-1b17127a386397e880aY45124Y9/51e6b9e:96fX:/23606a000 1d4/2_/731Yc4Xf3f686d3Z-0:-X55X04bX:Y_b YbdZ29_5bc0a/Xd:7Y6 : _a5_X5ZceXe 96Ye1:b_ZZff_7aXb50cX6b2ZZ/ 2b651aY8f8:a7X8YX81aee2354235-Xc:ae-_X6c728e7e1_2/5a3_5Z-26 X49Z4Y/8d:/95573Zb4_X9edf51"
}
```
-->
A7A1VJ000HEB2VSPDWVJMAWYNDC33RH9F11OB97UEOD8MNE61VMEJC1LL3X0ILH88UDI2ZTRB1UQSG08PNM17XYR4X2LR451ZBLCSRCDB0LNMZ5OTL85RHOFV1H9G2RHIBWSKHK61SUBGRRS73YVJEGXPIBE3QPF7V6QMK83RS852KJA2ZREJ23WVHCZVQEE4SKJ69SHHH87SJ8CUWJ5EU0RMFAT|5334
