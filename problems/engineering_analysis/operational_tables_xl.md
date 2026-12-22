---
name: Staff XL Operational Table Analysis
description: Derive capacity, SLO, cost, evaluation, and queue results from dense tables
type: qa
weight: 30
metadata:
  synthetic: true
---

# Problem

Perform each table analysis. Follow requested ordering and output format exactly.

# Test Cases

## case_1
Each service is evenly spread across its zones and must sustain peak after losing one zone. `Safe RPS` is per replica. Total replicas must be a multiple of zone count.

| Service | Peak RPS | Safe RPS | Zones |
|---|---:|---:|---:|
| api | 12500 | 700 | 3 |
| search | 18400 | 900 | 4 |
| billing | 7200 | 550 | 3 |
| profile | 9800 | 800 | 2 |
| catalog | 15000 | 1000 | 5 |
| worker | 6300 | 450 | 3 |

Output minimum replicas by service alphabetically as `service=count`.
-->
api=27;billing=21;catalog=20;profile=26;search=28;worker=21

## case_2
| Service | Requests | SLO | Errors |
|---|---:|---:|---:|
| A | 20000000 | 99.9% | 15000 |
| B | 8000000 | 99.95% | 3000 |
| C | 50000000 | 99.99% | 6000 |
| D | 12000000 | 99.9% | 9000 |
| E | 5000000 | 99.8% | 4000 |

Compute consumed error budget percentage. Sort descending, then service alphabetically. Output `service=percent`.
-->
C=120%;A=75%;B=75%;D=75%;E=40%

## case_3
| Team | Workers | Hours | Cost/hour |
|---|---:|---:|---:|
| core | 12 | 6 | $1.25 |
| data | 8 | 10 | $1.80 |
| edge | 15 | 4 | $0.90 |
| ml | 6 | 12 | $2.40 |

Sort team cost descending and append total. Use two decimal places.
-->
ml=172.80;data=144.00;core=90.00;edge=54.00;total=460.80

## case_4
Weights are correctness 5, reliability 3, efficiency 2.

| Model | Correctness | Reliability | Efficiency |
|---|---:|---:|---:|
| A | 82 | 70 | 90 |
| B | 78 | 84 | 72 |
| C | 88 | 60 | 95 |

Sort weighted score descending. Use one decimal place.
-->
C=81.0;A=80.0;B=78.6

## case_5
| Queue | Backlog | Arrivals/s | Workers | Per-worker/s |
|---|---:|---:|---:|---:|
| q1 | 900000 | 1000 | 12 | 100 |
| q2 | 1200000 | 1800 | 20 | 120 |
| q3 | 600000 | 2200 | 18 | 100 |
| q4 | 300000 | 500 | 5 | 140 |

Sort finite drain time ascending, then growing queues. Use minutes with at most two decimals.
-->
q4=25;q2=33.33;q1=75;q3=growing

## case_6
Each service is evenly spread across zones and must sustain peak after losing one zone. Total replicas must be a multiple of zone count.

| Service | Peak RPS | Safe RPS | Zones |
|---|---:|---:|---:|
| auth | 17200 | 650 | 3 |
| batch | 8400 | 420 | 4 |
| cache | 22100 | 1100 | 5 |
| edge | 9600 | 575 | 3 |
| feed | 13500 | 720 | 4 |
| graph | 7800 | 500 | 2 |
| index | 19200 | 850 | 3 |
| jobs | 6600 | 360 | 3 |
| media | 14800 | 900 | 4 |
| notify | 5200 | 410 | 2 |
| orders | 11700 | 640 | 3 |
| search | 25000 | 1050 | 5 |

Output minimum replicas alphabetically.
-->
auth=42;batch=28;cache=30;edge=27;feed=28;graph=32;index=36;jobs=30;media=24;notify=26;orders=30;search=30

## case_7
Compute consumed error budget percentage. Sort descending, then service alphabetically. Use one decimal place.

| Service | Requests | SLO | Errors |
|---|---:|---:|---:|
| auth | 30000000 | 99.95% | 12000 |
| batch | 8000000 | 99.9% | 5000 |
| cache | 50000000 | 99.99% | 4200 |
| edge | 12000000 | 99.8% | 9000 |
| feed | 20000000 | 99.95% | 14000 |
| graph | 6000000 | 99.9% | 2400 |
| index | 40000000 | 99.99% | 5000 |
| jobs | 10000000 | 99.9% | 7500 |
| media | 15000000 | 99.95% | 3000 |
| notify | 5000000 | 99.9% | 7000 |
| orders | 25000000 | 99.99% | 1800 |
| search | 60000000 | 99.95% | 21000 |
-->
feed=140.0%;notify=140.0%;index=125.0%;cache=84.0%;auth=80.0%;jobs=75.0%;orders=72.0%;search=70.0%;batch=62.5%;graph=40.0%;media=40.0%;edge=37.5%

## case_8
Compute team cost, sort descending, and append total. Use two decimal places.

| Team | Workers | Hours | Cost/hour |
|---|---:|---:|---:|
| auth | 14 | 7 | $1.20 |
| batch | 9 | 11 | $0.75 |
| cache | 20 | 5 | $1.05 |
| edge | 16 | 8 | $0.90 |
| feed | 11 | 9 | $1.35 |
| graph | 7 | 12 | $1.80 |
| index | 18 | 6 | $1.10 |
| jobs | 10 | 10 | $0.65 |
| media | 13 | 7 | $1.50 |
| notify | 8 | 9 | $0.80 |
| orders | 15 | 8 | $1.25 |
| search | 22 | 6 | $1.40 |
-->
search=184.80;graph=151.20;orders=150.00;media=136.50;feed=133.65;index=118.80;auth=117.60;edge=115.20;cache=105.00;batch=74.25;jobs=65.00;notify=57.60;total=1409.60
