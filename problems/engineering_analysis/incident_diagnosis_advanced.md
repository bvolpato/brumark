---
name: Staff Incident Diagnosis Decisions
description: Choose the next discriminating investigation step from incomplete operational evidence
type: qa
weight: 20
metadata:
  synthetic: true
  answer_format: multiple_choice
---

# Problem

For each scenario, choose the most discriminating next step. Output only the option letter.

# Test Cases

## case_1
Latency rises only in one region. Application CPU and database latency are normal there. Which next comparison best narrows the fault domain?

A. Regional load-balancer and network-path latency versus healthy regions
B. Company-wide source-code line count
C. Last month's storage bill
D. Global average CPU
-->
A

## case_2
User-visible failures rise, but server error count stays flat. The client library recently enabled automatic retries. What should be compared next?

A. Hostname lengths
B. Attempt-level failures versus logical request outcomes
C. Database table count
D. Deployment package size
-->
B

## case_3
Container CPU utilization looks low, but request latency and runnable-thread count are high. Which metric can reveal CPU quota pressure hidden by utilization?

A. Disk capacity
B. DNS TTL
C. CPU throttled time
D. Object count
-->
C

## case_4
Queue lag grows while aggregate consumer throughput is flat. One partition owns 70% of traffic. What should be inspected next?

A. Per-partition lag and consumer assignment
B. Average message length across all history
C. Producer source formatting
D. Dashboard color
-->
A

## case_5
Process RSS grows, managed-heap size stays flat, and garbage collections complete normally. Which evidence best distinguishes the next hypothesis?

A. Managed object names
B. Native allocation and memory-map breakdown
C. HTTP response codes
D. Queue retention
-->
B

## case_6
p99 latency spikes align with stop-the-world pauses, while p50 and request volume stay stable. What should be correlated next?

A. Pause traces with slow-request timestamps
B. Repository star count
C. Disk model names
D. Average response body size only
-->
A

## case_7
Gateway 5xx errors spike, and downstream request counters drop to zero at the same instant. What is the highest-value next evidence?

A. Downstream business metrics from last week
B. Gateway routing and upstream-connection errors
C. Client screen resolution
D. Database index size
-->
B

## case_8
Errors begin 20 minutes before a deployment and remain unchanged through rollout and rollback. What should the investigation prioritize?

A. Proving the deployment caused it
B. Repeating the rollback indefinitely
C. Events and dependency changes near the actual error onset
D. Ignoring the earlier timeline
-->
C

## case_9
Three regions show:

| Region | Error rate | App CPU | Gateway connect errors |
|---|---:|---:|---:|
| east | 0.2% | 55% | 0 |
| west | 8.0% | 52% | 940/min |
| central | 0.3% | 57% | 0 |

Which component is most directly implicated?

A. Global application CPU
B. West gateway connectivity
C. Central database
D. Client rendering
-->
B

## case_10
A queue receives 4,800 messages/s. Consumers complete 5,600/s, and backlog is 1,440,000. If rates remain stable, when does backlog drain?

A. 20 minutes
B. 30 minutes
C. 40 minutes
D. It grows indefinitely
-->
B

## case_11
Logical requests remain 10,000/min. Attempts rise from 10,200/min to 18,000/min after retries are enabled, while successful logical requests remain 9,800/min. What changed most?

A. User demand
B. Retry amplification
C. Success throughput
D. Request payload size
-->
B

## case_12
RSS rises 2 GB. Managed heap rises 50 MB, file-backed mappings rise 1.6 GB, and anonymous native memory rises 350 MB. Which accounts for most growth?

A. Managed heap
B. File-backed mappings
C. Anonymous native memory
D. Stack memory
-->
B

## case_13
A 99.9% SLO allows 10,000 errors in 30 days. The service records 1,500 errors in one day. Relative to even daily consumption, what is burn-rate multiple?

A. 1.5x
B. 3x
C. 4.5x
D. 15x
-->
C

## case_14
Timeline:

- 09:10 dependency certificate rotates
- 09:12 TLS failures begin
- 09:30 application deploy starts
- 09:40 rollback completes
- 09:45 TLS failures continue

Which event best matches onset and persistence?

A. Application deploy
B. Application rollback
C. Certificate rotation
D. Traffic increase
-->
C
