---
name: Staff XL Distributed Plan Accounting
description: Compute compound transfer, estimate, and skew metrics from synthetic plans
type: qa
weight: 30
metadata:
  synthetic: true
---

# Problem

Use decimal units. For broadcast, network MB is `build MB * workers`. For repartition, convert all inputs to MB and sum them. Estimate factor is `actual / estimated`. Hot multiple is `hot share / ideal worker share`.

Output exactly:

`network_mb=<n>;estimate_factor=<n>x;hot_multiple=<n>x`

# Test Cases

## case_1
Distribution: broadcast; build 48 MB; 75 workers. Estimated rows 6,000; actual rows 2,400,000. Hot key share 42%; 24 workers.
-->
network_mb=3600;estimate_factor=400x;hot_multiple=10.08x

## case_2
Distribution: broadcast; build 125 MB; 32 workers. Estimated rows 1,500; actual rows 900,000. Hot key share 35%; 16 workers.
-->
network_mb=4000;estimate_factor=600x;hot_multiple=5.6x

## case_3
Distribution: repartition; left 800 GB; right 20 GB. Estimated rows 120,000; actual rows 18,000,000. Hot key share 22%; 50 workers.
-->
network_mb=820000;estimate_factor=150x;hot_multiple=11x

## case_4
Distribution: broadcast; build 8.5 MB; 120 workers. Estimated rows 900; actual rows 7,200,000. Hot key share 18%; 64 workers.
-->
network_mb=1020;estimate_factor=8000x;hot_multiple=11.52x

## case_5
Distribution: repartition; left 1.2 TB; right 350 GB. Estimated rows 300,000; actual rows 4,500,000. Hot key share 61%; 12 workers.
-->
network_mb=1550000;estimate_factor=15x;hot_multiple=7.32x

## case_6
Sum network across stages and take maximum estimate and hot multiples.

| Stage | Distribution | Build MB | Left MB | Right MB | Workers | Estimated | Actual | Hot share |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | repartition | - | 12000 | 7000 | 32 | 1200 | 480000 | 27% |
| 2 | broadcast | 24 | - | - | 16 | 25000 | 3750000 | 27% |
| 3 | repartition | - | 4500 | 300 | 48 | 1200 | 30000 | 18% |
| 4 | broadcast | 150 | - | - | 32 | 500 | 6000 | 27% |
| 5 | repartition | - | 95000 | 22000 | 16 | 80000 | 2000000 | 36% |
| 6 | repartition | - | 38000 | 7000 | 16 | 80000 | 960000 | 27% |
| 7 | broadcast | 48 | - | - | 48 | 80000 | 960000 | 36% |
| 8 | broadcast | 150 | - | - | 16 | 1200 | 30000 | 49% |
-->
network_mb=195688;estimate_factor=400x;hot_multiple=17.28x

## case_7
Sum network across stages and take maximum estimate and hot multiples.

| Stage | Distribution | Build MB | Left MB | Right MB | Workers | Estimated | Actual | Hot share |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | broadcast | 150 | - | - | 32 | 80000 | 6400000 | 12% |
| 2 | repartition | - | 38000 | 300 | 48 | 500 | 6000 | 36% |
| 3 | broadcast | 12.5 | - | - | 32 | 25000 | 2000000 | 49% |
| 4 | repartition | - | 38000 | 1800 | 24 | 1200 | 180000 | 36% |
| 5 | broadcast | 96 | - | - | 64 | 5000 | 400000 | 49% |
| 6 | broadcast | 96 | - | - | 48 | 80000 | 2000000 | 27% |
| 7 | repartition | - | 38000 | 22000 | 64 | 80000 | 960000 | 27% |
| 8 | broadcast | 24 | - | - | 32 | 5000 | 60000 | 49% |
-->
network_mb=154820;estimate_factor=150x;hot_multiple=31.36x

## case_8
Sum network across stages and take maximum estimate and hot multiples.

| Stage | Distribution | Build MB | Left MB | Right MB | Workers | Estimated | Actual | Hot share |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | broadcast | 24 | - | - | 32 | 25000 | 2000000 | 12% |
| 2 | repartition | - | 38000 | 300 | 64 | 80000 | 12000000 | 49% |
| 3 | repartition | - | 95000 | 22000 | 64 | 25000 | 625000 | 12% |
| 4 | broadcast | 96 | - | - | 16 | 1200 | 14400 | 18% |
| 5 | repartition | - | 38000 | 7000 | 24 | 80000 | 2000000 | 36% |
| 6 | broadcast | 150 | - | - | 16 | 500 | 12500 | 12% |
| 7 | broadcast | 48 | - | - | 32 | 500 | 200000 | 49% |
| 8 | broadcast | 12.5 | - | - | 64 | 500 | 200000 | 36% |
-->
network_mb=207340;estimate_factor=400x;hot_multiple=31.36x
