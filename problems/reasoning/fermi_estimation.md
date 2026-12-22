---
name: Operational Capacity Estimation
description: Parameterized Fermi estimates requiring chained unit conversions
type: qa
weight: 4.0
metadata:
  scoring: judge
  judge_threshold: 0.5
  judge_accuracy_threshold: 0.8
  judge_task: "Verify the answer is a reasonable estimate near the reference value and the chained unit conversion is sound"
---

# Problem

Give your best estimate for each question. Show the final number and requested unit.

# Test Cases

## case_1
An ingestion service receives 240 events per second from each of 18,000 hosts. Average event size is 220 bytes. Estimate raw storage required for 7 days in decimal TB.
-->
About 575 TB
574.8 TB
574.80192 TB
≈575 TB (5.75e14 bytes)
≈575 TB (5.75×10^14 bytes)
≈575 TB (5.75×10^14 bytes, 574.8 TB)
≈575 TB (5.75×10^14 bytes ≈ 574.8 TB)

## case_2
A conference has 420 attendees. Estimate that 70% drink coffee and each coffee drinker consumes 1.8 cups averaging 240 mL. Estimate total coffee required in liters.
-->
About 127 liters
127.008 L
127.008 liters
≈127 liters (127,008 mL)

## case_3
A parcel hub must deliver 82,000 parcels per day. A van has space for 110 parcels, but route planning uses only 85% of capacity on average. Estimate the minimum number of vans required, rounding up.
-->
About 878 vans

## case_4
A 24-floor building has 160 meters of exterior perimeter per floor and 3.2 meters of exterior height per floor. Windows cover 25% of wall area. Paint needs two coats and covers 8 square meters per liter. Estimate liters of paint required.
-->
About 2304 liters

## case_5
Twelve cameras each store one 180 KB frame every 8 seconds. Estimate storage for 30 days in decimal GB.
-->
About 700 GB
699.8 GB
699.84 GB
700 GB

## case_6
A town of 35,000 residents needs 3 liters of emergency water per resident per day for 5 days. Each tanker carries 18,000 liters. Estimate tankers required, rounding up.
-->
About 30 tankers

## case_7
A service has 1.2 million registered users. Estimate that 8% are active during peak load and each active user produces 2.5 API requests per minute. Estimate peak requests per second.
-->
About 4000 requests per second
4e3 req/s

## case_8
A deployment uses 850 sensors. Each consumes 0.35 Wh per day. Estimate battery capacity needed for 90 days with a 20% reserve, in kWh.
-->
About 32.13 kWh
32.1 kWh
32130 Wh
≈32.1 kWh
≈32.1 kWh (32.13 kWh)
