---
name: Staff XL Conditional CI DAG Resolution
description: Resolve path filters, dependency blocking, optional jobs, and merge gates
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_expert_problems.py
---

# Problem

Process jobs in listed order; dependencies always name earlier jobs.

- A job is eligible when `Runs for` contains `*` or any changed component.
- An eligible job runs only if every need ran with effective success.
- An optional failed job has effective status `optional-failure`, which satisfies
  dependents. Any skipped, blocked, or ordinary failed need blocks the job.
- Ineligible required jobs are neutral. Merge is allowed only when every
  eligible required job ran with ordinary `success`; optional does not excuse a
  required job's own failure.

Output all jobs that ran and all blocked jobs in listed order:
`ran=<ids or ->;blocked=<ids or ->;merge=<yes|no>`.

# Test Cases

## case_1
Changed components: db,infra,worker

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J01 | - | * | success | no | no |
| J02 | J01 | api,frontend | success | no | no |
| J03 | - | * | success | yes | no |
| J04 | J01,J02,J03 | * | success | no | no |
| J05 | J03 | infra | success | yes | yes |
| J06 | J01,J02,J03 | * | failure | no | no |
| J07 | - | worker | success | yes | no |
| J08 | J02,J05 | infra | success | no | no |
| J09 | J01,J03,J06 | docs,frontend | success | no | yes |
| J10 | - | * | success | no | yes |
| J11 | - | db,infra | success | no | yes |
| J12 | - | frontend,worker | success | no | yes |
| J13 | J03,J08,J11 | db,frontend | success | no | no |
| J14 | J02,J11,J13 | api | success | no | yes |
| J15 | J08,J09,J10 | frontend | success | no | no |
| J16 | J03 | db | failure | no | no |
| J17 | J04 | api | success | no | no |
| J18 | J08,J09 | api,frontend | success | no | yes |
| J19 | - | * | success | no | no |
| J20 | J02,J11,J15 | infra | success | no | yes |
| J21 | - | * | success | no | no |
| J22 | J03 | worker | failure | no | yes |
| J23 | - | frontend,infra | success | yes | no |
| J24 | J23 | api,infra | success | no | no |
| J25 | - | api | success | no | no |
| J26 | J25 | * | success | no | no |
| J27 | - | infra | failure | no | yes |
| J28 | J01,J16 | docs | success | no | no |
| J29 | - | * | failure | no | no |
| J30 | J14,J26 | docs,worker | success | no | no |
| J31 | J21 | frontend,worker | success | no | yes |
| J32 | J15 | db | failure | yes | no |
| J33 | J03,J25,J30 | * | success | no | no |
| J34 | J13,J28 | * | success | no | no |
| J35 | J32 | * | failure | yes | yes |
-->
ran=J01,J03,J05,J07,J10,J11,J12,J16,J19,J21,J22,J23,J24,J27,J29,J31;blocked=J04,J06,J08,J13,J20,J26,J30,J32,J33,J34,J35;merge=no
## case_2
Changed components: api,frontend,worker

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J01 | - | infra | success | no | yes |
| J02 | J01 | api,frontend | success | yes | no |
| J03 | J02 | db | success | no | yes |
| J04 | - | docs | success | no | yes |
| J05 | J01,J03 | db | success | no | no |
| J06 | - | * | failure | no | no |
| J07 | - | * | success | no | no |
| J08 | - | frontend,worker | failure | no | no |
| J09 | - | api,db | success | no | yes |
| J10 | J02,J04,J06 | * | success | no | no |
| J11 | J09 | * | failure | no | yes |
| J12 | J08,J09 | infra | success | no | no |
| J13 | - | * | success | yes | no |
| J14 | J11 | docs,infra | success | yes | no |
| J15 | J09 | frontend | success | no | yes |
| J16 | J01,J05,J06 | db,docs | success | no | no |
| J17 | J05 | api,worker | success | no | no |
| J18 | J14,J15 | * | success | yes | yes |
| J19 | - | db | success | no | yes |
| J20 | J15 | * | success | no | no |
| J21 | - | * | success | no | yes |
| J22 | - | db,docs | success | no | no |
| J23 | - | * | success | yes | yes |
| J24 | J08,J14,J19 | docs,infra | success | no | no |
| J25 | - | infra | failure | yes | no |
| J26 | J03,J13 | api,infra | success | yes | yes |
| J27 | - | api,docs | failure | no | yes |
| J28 | - | db,frontend | success | no | no |
| J29 | - | infra | success | yes | no |
| J30 | J24 | docs,infra | failure | no | yes |
| J31 | J19,J25 | docs | success | yes | yes |
| J32 | - | frontend | success | no | no |
| J33 | - | * | success | yes | no |
| J34 | J11,J25,J31 | * | success | no | no |
| J35 | - | * | success | no | no |
-->
ran=J06,J07,J08,J09,J11,J13,J15,J20,J21,J23,J27,J28,J32,J33,J35;blocked=J02,J10,J17,J18,J26,J34;merge=no
## case_3
Changed components: api,worker

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J01 | - | docs | success | no | no |
| J02 | J01 | api,worker | success | yes | no |
| J03 | - | api,worker | failure | no | no |
| J04 | - | api,infra | success | no | no |
| J05 | - | * | failure | no | no |
| J06 | - | api,docs | failure | yes | yes |
| J07 | J04 | docs | success | no | yes |
| J08 | J01,J05 | api,infra | success | yes | no |
| J09 | J06 | docs,worker | success | no | no |
| J10 | J05,J08,J09 | * | failure | no | no |
| J11 | - | docs,worker | success | yes | yes |
| J12 | - | db,worker | failure | no | no |
| J13 | - | api,docs | failure | no | no |
| J14 | - | * | success | yes | no |
| J15 | J01,J02 | * | success | no | no |
| J16 | J03 | api,db | failure | no | no |
| J17 | J02,J04,J09 | db | success | no | no |
| J18 | - | docs,frontend | failure | no | no |
| J19 | J02,J07,J14 | infra | success | no | yes |
| J20 | J01 | api,worker | success | no | no |
| J21 | J10 | * | failure | no | no |
| J22 | J04,J18,J21 | * | success | no | no |
| J23 | J06 | docs | success | no | yes |
| J24 | - | * | success | no | no |
| J25 | J04 | * | success | no | no |
| J26 | - | docs | success | yes | yes |
| J27 | - | worker | success | no | yes |
| J28 | J06,J14 | docs,frontend | success | no | yes |
| J29 | J17 | api | success | no | no |
| J30 | J11,J17 | docs | success | no | no |
| J31 | J05,J12,J23 | worker | success | no | yes |
| J32 | J03,J06,J28 | * | success | no | no |
| J33 | - | api,docs | success | no | no |
| J34 | J15 | docs | success | no | no |
| J35 | - | infra | success | yes | no |
-->
ran=J03,J04,J05,J06,J09,J11,J12,J13,J14,J24,J25,J27,J33;blocked=J02,J08,J10,J15,J16,J20,J21,J22,J29,J31,J32;merge=no
## case_4
Changed components: frontend,infra

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J01 | - | infra,worker | success | no | yes |
| J02 | J01 | * | success | no | yes |
| J03 | J01,J02 | * | failure | no | no |
| J04 | J03 | db | success | no | no |
| J05 | J02,J03,J04 | docs | success | no | no |
| J06 | J03,J04 | frontend,infra | success | no | no |
| J07 | - | * | failure | no | no |
| J08 | J01,J02,J03 | docs,frontend | success | no | no |
| J09 | J06 | db,docs | success | yes | no |
| J10 | J05 | docs | success | no | no |
| J11 | - | db,infra | success | no | yes |
| J12 | J11 | db,docs | success | no | no |
| J13 | - | api,worker | success | no | yes |
| J14 | J04 | infra | success | yes | yes |
| J15 | - | infra | failure | no | yes |
| J16 | J12 | api,db | success | no | no |
| J17 | - | * | success | no | yes |
| J18 | - | * | success | no | no |
| J19 | J01,J17 | docs,infra | success | no | no |
| J20 | J11 | * | failure | no | yes |
| J21 | J01,J03,J08 | worker | success | no | no |
| J22 | J19 | * | success | yes | yes |
| J23 | J10,J22 | frontend,worker | success | no | no |
| J24 | - | api,frontend | success | no | no |
| J25 | J21 | db,frontend | success | no | no |
| J26 | J02,J16 | api,worker | success | no | yes |
| J27 | - | api | success | no | no |
| J28 | J05,J12 | frontend,worker | failure | no | yes |
| J29 | J10,J19 | worker | success | no | yes |
| J30 | J05,J22,J23 | docs,infra | success | no | yes |
| J31 | J05,J24,J25 | api | success | no | yes |
| J32 | - | db,frontend | failure | no | no |
| J33 | - | api,frontend | success | no | yes |
| J34 | - | * | success | no | yes |
| J35 | J21,J30 | api | success | no | yes |
-->
ran=J01,J02,J03,J07,J11,J15,J17,J18,J19,J20,J22,J24,J32,J33,J34;blocked=J06,J08,J14,J23,J25,J28,J30;merge=no
## case_5
Changed components: frontend

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J01 | - | * | failure | no | no |
| J02 | - | docs | success | no | yes |
| J03 | J01 | frontend,infra | success | yes | no |
| J04 | J01,J02 | db,docs | failure | yes | no |
| J05 | J04 | api,infra | failure | no | yes |
| J06 | - | api | success | no | yes |
| J07 | - | * | success | no | no |
| J08 | - | frontend,infra | success | no | no |
| J09 | J07 | * | failure | no | no |
| J10 | J02,J07 | db | success | no | no |
| J11 | - | worker | failure | no | no |
| J12 | J02,J04,J08 | infra | failure | no | no |
| J13 | J10,J12 | * | success | no | no |
| J14 | - | worker | success | no | no |
| J15 | J04,J07,J09 | frontend | success | no | no |
| J16 | J12 | infra | failure | no | yes |
| J17 | J02 | frontend,worker | success | yes | no |
| J18 | J05 | api | success | no | no |
| J19 | J04 | db,frontend | success | no | no |
| J20 | J08,J17 | worker | success | no | no |
| J21 | - | frontend | success | no | no |
| J22 | - | docs,infra | success | yes | yes |
| J23 | J02,J12,J13 | docs,infra | success | no | no |
| J24 | J07,J19 | docs,frontend | success | yes | yes |
| J25 | J04 | * | success | yes | yes |
| J26 | - | db,worker | success | yes | yes |
| J27 | J03,J08 | worker | success | no | no |
| J28 | - | api,worker | success | no | no |
| J29 | - | worker | failure | no | no |
| J30 | - | frontend,infra | failure | no | no |
| J31 | J22,J23,J29 | db,docs | failure | no | yes |
| J32 | - | db | success | no | yes |
| J33 | J07 | api | success | no | no |
| J34 | J08,J15 | api | success | no | no |
| J35 | - | docs | success | yes | no |
-->
ran=J01,J07,J08,J09,J21,J30;blocked=J03,J13,J15,J17,J19,J24,J25;merge=no
