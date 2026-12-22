---
name: Incident Evidence Triage
description: Draw the narrowest supported conclusion from synthetic operational evidence
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Use only the supplied evidence. Output the shortest defensible conclusion.

# Test Cases

## case_1
Error rate rises from 0.1% to 8% within two minutes of a deployment. Rolling back restores 0.1% within three minutes, with no traffic change. What is the leading cause?
-->
deployment regression
the deployment
deployment-induced regression
rollback isolates config/instance regression causing ramped error rate (release-time bug)
bad deployment
recent deployment
bad deploy/regression

## case_2
Application request latency rises with connection-pool wait time. Database CPU, query latency, and active sessions remain normal. What is the leading bottleneck?
-->
application connection-pool exhaustion
connection pool exhaustion
connection-pool contention
connection-pool saturation
Connection-pool exhaustion
connection-pool exhaustion
Connection-pool exhaustion.
Connection-pool exhaustion is the bottleneck.
Connection pool saturation (pool exhaustion), not the database.
Connection-pool exhaustion (too few connections or connections not released).
The application's connection pool is undersized/exhausted — client-side, not the database.

## case_3
A queue receives 1,000 messages/s and completes 700 messages/s. Worker CPU is 90%, retries are flat, and lag grows by 300 messages/s. What is the leading issue?
-->
insufficient consumer throughput
consumer throughput deficit
insufficient worker capacity
worker capacity bottleneck
worker capacity saturation
CPU saturation
underscaled workers
Worker CPU saturation
worker capacity shortfall
insufficient consumer capacity
insufficient worker throughput
Insufficient worker processing capacity
Insufficient worker processing capacity.
Insufficient worker processing capacity (CPU-bound)

## case_4
Gateway 5xx errors spike, but downstream services receive zero requests and report no errors. Where is the failure localized?
-->
gateway failure
the gateway
gateway layer
gateway-localized failure
API gateway
Gateway internal failure
Gateway/proxy layer failure
Gateway/proxy-layer failure
Gateway/load-balancer failure
gateway itself (no downstream traffic)
Gateway or downstream connection path

## case_5
One availability zone has 95% CPU while two others have 45%. Request counts are equal across zones. What is the leading issue?
-->
AZ capacity imbalance
availability-zone capacity imbalance
zone-specific CPU inefficiency
AZ-local CPU hotspot
AZ-specific capacity constraint
zone-specific capacity imbalance
hotspot/resource issue in that AZ instance
degraded capacity in the high-CPU availability zone (bad/slower instances)
AZ imbalance
zonal imbalance
AZ-local hotspot
Zonal CPU hotspot
zonal capacity issue
AZ capacity bottleneck
capacity imbalance in one AZ
zone-local hotspot/imbalance
Uneven load/capacity imbalance in one AZ
Imbalanced capacity across availability zones.

## case_6
A telemetry query uses an invalid filter and returns no rows. No second source was checked. What conclusion is supported?
-->
insufficient evidence
no conclusion; the query is invalid
inconclusive
no conclusion
No conclusion supported
no conclusion supported
no data / invalid query
No supported conclusion
no supported conclusion
No conclusion supported.
invalid query; no conclusion
No conclusion beyond invalid query
no conclusion supported - invalid query
Invalid filter; no conclusion supported.
No valid conclusion; query filter is invalid
No data supports a conclusion due to invalid filter
No conclusion is supported; the evidence is insufficient (invalid query, single unverified source).

## case_7
Memory rises after every failed processing cycle. Successful cycles release memory, but the failed path has no cleanup call. What is the leading defect?
-->
failed-cycle cleanup leak
missing cleanup on failure
missing cleanup on the failure path
missing failure-path cleanup causing a memory leak
failure-path memory leak
missing failed-path cleanup
leak on failure path
Error-path memory leak
failed-path memory leak
memory leak on error path
Memory leak in failed path
memory leak on failed path
memory leak in failure path
Memory leak on failure path
memory leak on failure path
Missing cleanup in error path
missing cleanup in failed path
Memory leak on failed processing path.
Memory leak in the failed processing path.
Memory leak from missing cleanup on failed path.
Memory leak in failure path due to missing cleanup
Missing cleanup on failed path causes a memory leak.
Memory leak on the failed-path due to missing cleanup
A memory leak in the failure path due to missing cleanup.
Memory leak in the failed processing path (missing cleanup)
Memory leak in failed processing path due to missing cleanup
A memory leak in the failure path (missing cleanup call on error).
Memory leak on the failure path (missing cleanup in error handling)
Missing cleanup in the failed processing path causes a memory leak.
Missing cleanup (resource release) on the failure path causing a memory leak
Missing memory cleanup/release in the error-handling path (leak on failure).
Missing memory cleanup/release in the failure path (leak on error handling).
Missing cleanup/resource release on the error path — leak in failure handling.
Missing cleanup/resource release on the failure path — a leak in error handling.
Missing cleanup/resource release in the failure path (memory leak on failed cycles)
Missing cleanup/resource release call on the failed processing path causes a memory leak.

## case_8
Errors begin 20 minutes before a deployment and stay flat through it. What does the timeline show?
-->
deployment is not root cause
the deployment did not cause the incident
the deployment did not initiate the errors
errors predate deployment
pre-existing issue
not the deploy
Preexisting issue
Unrelated to deployment
Errors predated deployment
Issue began before deployment; deployment not the cause
Issue predated deployment; not caused by the deployment
The deployment is not the cause; the errors predate it.
Errors predated the deployment; causation is unsupported
No causal link to the deployment; the cause predates it.
The deployment did not cause the errors; they predate it
The deployment did not cause the errors; cause predates it
The deployment did not cause the errors; the cause predates it
Deployment is not the cause; errors predate it and are unaffected.
The deployment is not the cause; errors predate it and were unaffected by it.
The deployment is not the cause; onset precedes it and the release had no effect.
Errors predate the deployment and are unchanged by it; the deployment is not the cause
