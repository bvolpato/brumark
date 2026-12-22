---
name: Staff XXL Conditional CI DAG Resolution
description: Resolve large path-filtered CI graphs and merge gates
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
Changed components: db,docs,infra

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J001 | - | db,worker | success | no | no |
| J002 | - | infra,worker | success | yes | no |
| J003 | - | api,infra | success | yes | yes |
| J004 | J003 | frontend,infra | success | no | no |
| J005 | - | docs | failure | no | no |
| J006 | - | api,worker | success | no | yes |
| J007 | - | api,worker | success | no | no |
| J008 | J003,J005,J007 | * | success | no | yes |
| J009 | J008 | * | success | no | no |
| J010 | J009 | api | success | no | no |
| J011 | J006 | * | success | yes | no |
| J012 | J001,J002,J006 | * | success | no | no |
| J013 | - | frontend | failure | no | yes |
| J014 | J013 | api,infra | success | no | no |
| J015 | J004 | db,frontend | success | no | no |
| J016 | J006 | infra | success | no | yes |
| J017 | J003 | frontend | success | no | no |
| J018 | - | frontend | failure | yes | yes |
| J019 | J006,J007,J009 | api,db | success | no | no |
| J020 | J013 | api,docs | success | no | yes |
| J021 | J014,J018,J020 | frontend,infra | success | no | no |
| J022 | J006 | api,infra | success | no | no |
| J023 | J007,J019 | db | success | no | no |
| J024 | J003,J016,J020 | * | failure | no | no |
| J025 | J008 | db,frontend | success | no | no |
| J026 | J004,J012 | docs | success | no | no |
| J027 | - | api,infra | success | no | no |
| J028 | J005 | api,frontend | failure | no | no |
| J029 | - | * | success | yes | no |
| J030 | J005,J015 | db | success | no | no |
| J031 | J022 | frontend | success | no | no |
| J032 | J015,J016 | frontend,worker | success | no | no |
| J033 | J016,J027,J031 | api,frontend | success | no | yes |
| J034 | J009,J033 | docs,infra | success | yes | no |
| J035 | J013,J020,J033 | db,docs | success | no | yes |
| J036 | J007,J033 | infra | success | no | yes |
| J037 | - | api,db | success | yes | no |
| J038 | - | infra | success | yes | yes |
| J039 | - | infra,worker | success | no | yes |
| J040 | - | frontend | success | no | no |
| J041 | J001,J036 | * | success | no | no |
| J042 | J025 | api,infra | success | no | no |
| J043 | J012,J037 | * | success | no | no |
| J044 | J028 | docs | success | no | yes |
| J045 | - | * | success | no | no |
| J046 | - | worker | success | no | no |
| J047 | - | db | failure | no | no |
| J048 | J023 | api | success | no | no |
| J049 | J014 | docs | success | no | no |
| J050 | - | db,frontend | failure | no | no |
| J051 | J014,J033,J045 | frontend,worker | success | no | no |
| J052 | - | * | success | no | no |
| J053 | J011,J027 | frontend,worker | success | yes | yes |
| J054 | - | worker | success | yes | no |
| J055 | J038 | docs | success | no | no |
| J056 | J021,J040 | frontend | success | no | no |
| J057 | J027,J033 | api | success | no | no |
| J058 | J032 | frontend,infra | success | no | no |
| J059 | - | infra | success | no | yes |
| J060 | - | docs,infra | success | no | yes |
| J061 | - | api,infra | success | no | yes |
| J062 | J005,J024,J052 | * | success | no | no |
| J063 | J037,J044 | api | success | no | no |
| J064 | J011,J031 | api | success | yes | yes |
| J065 | J035 | db,worker | failure | yes | yes |
| J066 | - | * | success | no | yes |
| J067 | J035 | db,infra | success | no | no |
| J068 | J017,J022,J034 | db | success | yes | no |
| J069 | J003,J014,J061 | * | success | no | no |
| J070 | - | * | success | no | no |
| J071 | J008,J062 | frontend | success | yes | no |
| J072 | J034 | frontend,infra | success | no | yes |
| J073 | J006,J010 | * | success | no | yes |
| J074 | J024 | * | success | no | no |
| J075 | J071 | * | failure | no | no |
| J076 | J012,J014,J047 | db | success | no | yes |
| J077 | J004,J059 | * | success | no | no |
| J078 | - | * | failure | no | no |
| J079 | J001,J078 | * | failure | no | no |
| J080 | J038 | * | success | no | no |
| J081 | J074 | frontend | success | no | yes |
| J082 | J042,J045 | db,infra | success | no | no |
| J083 | J018,J057,J069 | docs | success | yes | no |
| J084 | J014,J069 | docs | success | yes | yes |
| J085 | - | infra | success | no | yes |
| J086 | J012 | * | success | no | yes |
| J087 | J011,J035 | worker | success | no | yes |
| J088 | J059,J080,J085 | db | success | no | no |
| J089 | J002 | * | success | no | yes |
| J090 | J004,J039,J072 | docs | success | no | no |
| J091 | - | worker | success | no | yes |
| J092 | - | * | success | no | no |
| J093 | - | db,worker | failure | no | no |
| J094 | - | db | failure | yes | yes |
| J095 | J031 | * | success | no | no |
| J096 | J067 | worker | success | no | no |
| J097 | J043,J073 | api | success | no | yes |
| J098 | J051 | docs,worker | success | no | yes |
| J099 | - | worker | success | no | no |
| J100 | J067,J094 | worker | success | no | yes |
-->
ran=J001,J002,J003,J004,J005,J015,J027,J029,J037,J038,J039,J045,J047,J050,J052,J055,J059,J060,J061,J066,J070,J077,J078,J080,J085,J088,J089,J092,J093,J094;blocked=J008,J009,J011,J012,J014,J016,J019,J020,J021,J022,J023,J024,J025,J026,J030,J034,J035,J036,J041,J042,J043,J044,J049,J058,J062,J065,J067,J068,J069,J072,J073,J074,J075,J076,J079,J082,J083,J084,J086,J090,J095,J098;merge=no
## case_2
Changed components: frontend

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J001 | - | frontend,worker | failure | no | no |
| J002 | J001 | docs | success | no | no |
| J003 | J001 | api | failure | no | no |
| J004 | J002 | infra | success | no | no |
| J005 | J001,J002 | infra,worker | success | no | no |
| J006 | J002,J005 | api,docs | success | no | no |
| J007 | J001 | frontend,worker | success | no | no |
| J008 | J002,J005 | frontend | success | no | no |
| J009 | J001,J007,J008 | db,frontend | failure | no | no |
| J010 | J003,J004 | db,docs | success | no | no |
| J011 | J005,J010 | docs | success | no | no |
| J012 | J009 | * | success | no | yes |
| J013 | J009 | frontend | failure | no | yes |
| J014 | J001,J004,J012 | worker | success | no | no |
| J015 | J003,J008 | * | success | no | no |
| J016 | J004,J007,J012 | frontend,infra | success | yes | no |
| J017 | - | worker | success | no | no |
| J018 | - | db,worker | success | no | no |
| J019 | J002,J004,J005 | infra | success | no | no |
| J020 | J004,J016,J019 | infra | failure | no | yes |
| J021 | J015 | db,infra | failure | no | yes |
| J022 | - | * | success | yes | yes |
| J023 | J011 | frontend | success | no | no |
| J024 | J005,J014,J017 | api,worker | success | no | no |
| J025 | J002,J013 | docs | success | no | no |
| J026 | - | * | success | no | no |
| J027 | J015,J025 | * | failure | no | no |
| J028 | J004 | db,docs | success | no | no |
| J029 | - | db,docs | success | no | yes |
| J030 | - | api | success | no | yes |
| J031 | J021 | docs,infra | failure | no | no |
| J032 | J008,J020 | api | success | no | yes |
| J033 | J023 | frontend,infra | success | no | no |
| J034 | J015,J017,J018 | frontend | success | yes | yes |
| J035 | J014 | infra | success | no | no |
| J036 | J001 | api,frontend | success | no | no |
| J037 | - | docs | success | no | no |
| J038 | J001,J004,J024 | db,frontend | failure | no | yes |
| J039 | J032 | * | success | no | no |
| J040 | - | infra | failure | no | no |
| J041 | J026 | api,db | success | no | no |
| J042 | - | docs,frontend | success | yes | no |
| J043 | - | frontend,infra | success | no | yes |
| J044 | J036 | * | success | no | no |
| J045 | J033 | * | success | no | no |
| J046 | - | frontend | success | no | no |
| J047 | J003,J004,J010 | * | success | yes | no |
| J048 | J025 | * | success | no | no |
| J049 | - | frontend | success | no | no |
| J050 | J005,J018,J037 | worker | success | no | no |
| J051 | J005,J017,J036 | docs,frontend | success | no | no |
| J052 | - | * | success | no | yes |
| J053 | - | docs,frontend | failure | yes | no |
| J054 | - | infra | success | no | yes |
| J055 | - | worker | success | yes | no |
| J056 | J049 | db,worker | success | no | no |
| J057 | - | api,docs | success | no | no |
| J058 | J020,J021,J055 | db,worker | success | yes | no |
| J059 | - | * | success | no | no |
| J060 | - | * | success | no | no |
| J061 | J022,J030,J044 | db | success | yes | yes |
| J062 | - | api,worker | failure | no | no |
| J063 | - | * | success | no | no |
| J064 | - | worker | success | no | yes |
| J065 | - | * | success | no | no |
| J066 | - | api,worker | success | no | no |
| J067 | - | * | failure | yes | yes |
| J068 | J033 | db | success | no | no |
| J069 | - | db | success | no | no |
| J070 | J010,J034 | * | success | no | no |
| J071 | J011 | infra | success | yes | no |
| J072 | J003,J017,J056 | * | success | no | no |
| J073 | J022,J066 | docs,infra | failure | no | yes |
| J074 | J021,J038,J040 | api,infra | failure | no | no |
| J075 | - | api,db | success | no | yes |
| J076 | J013 | api,frontend | success | no | no |
| J077 | J002,J007,J058 | docs | success | yes | no |
| J078 | J030,J057,J069 | * | failure | no | no |
| J079 | J029 | infra | success | no | no |
| J080 | - | * | success | no | no |
| J081 | J008,J043,J065 | frontend | failure | no | no |
| J082 | J013,J015 | docs | success | no | no |
| J083 | J023,J027 | * | success | no | no |
| J084 | J018 | worker | failure | no | yes |
| J085 | J024,J049,J056 | docs | failure | yes | no |
| J086 | - | docs,frontend | success | no | no |
| J087 | - | api | success | no | no |
| J088 | J031 | * | failure | no | no |
| J089 | - | db | success | no | yes |
| J090 | J004,J012 | api | success | no | yes |
| J091 | - | * | success | no | yes |
| J092 | J012,J015,J042 | * | success | no | no |
| J093 | J061 | * | success | no | no |
| J094 | J045 | docs | success | no | no |
| J095 | - | frontend | success | no | no |
| J096 | J093 | docs | failure | yes | no |
| J097 | J080 | * | success | yes | yes |
| J098 | J020 | worker | success | no | no |
| J099 | - | infra | success | no | yes |
| J100 | J001,J027 | api | success | no | no |
-->
ran=J001,J022,J026,J042,J043,J046,J049,J052,J053,J059,J060,J063,J065,J067,J080,J086,J091,J095,J097;blocked=J007,J008,J009,J012,J013,J015,J016,J023,J027,J033,J034,J036,J038,J039,J044,J045,J047,J048,J051,J070,J072,J076,J078,J081,J083,J088,J092,J093;merge=no
## case_3
Changed components: api,db

| Job | Needs | Runs for | Outcome | Optional | Required |
|---|---|---|---|---|---|
| J001 | - | db,docs | success | no | no |
| J002 | - | * | success | no | no |
| J003 | - | db,worker | success | no | no |
| J004 | J001 | worker | success | no | no |
| J005 | J001,J003,J004 | * | success | no | yes |
| J006 | - | frontend,worker | success | no | no |
| J007 | - | * | success | no | no |
| J008 | J004,J007 | api,db | success | no | yes |
| J009 | J003,J004,J005 | * | success | no | no |
| J010 | J001,J005,J007 | frontend | success | no | no |
| J011 | J004,J008 | frontend,infra | success | no | yes |
| J012 | - | db,worker | success | no | no |
| J013 | J002,J006,J012 | api,infra | success | no | no |
| J014 | - | db | success | no | no |
| J015 | J002,J012,J013 | * | success | no | no |
| J016 | J006,J009 | worker | failure | no | no |
| J017 | J004 | frontend | failure | no | no |
| J018 | J012 | worker | failure | no | no |
| J019 | J004,J015,J016 | * | success | no | yes |
| J020 | - | * | success | no | no |
| J021 | J006,J012 | frontend | failure | no | no |
| J022 | J017 | worker | success | no | no |
| J023 | J006 | frontend,infra | success | no | yes |
| J024 | J017 | * | success | no | no |
| J025 | - | * | success | no | yes |
| J026 | J023 | * | success | no | no |
| J027 | - | api,frontend | success | no | no |
| J028 | J008,J009,J012 | db,worker | success | no | no |
| J029 | J011 | db | success | no | no |
| J030 | J004 | infra,worker | success | yes | yes |
| J031 | J015,J018 | db | success | no | no |
| J032 | - | api,docs | success | no | no |
| J033 | J014,J028,J031 | infra,worker | success | no | no |
| J034 | J012,J013 | * | success | no | no |
| J035 | - | frontend,worker | success | no | yes |
| J036 | - | * | failure | no | yes |
| J037 | J005 | docs,frontend | success | no | no |
| J038 | J025,J027,J033 | * | success | no | yes |
| J039 | J021 | * | success | no | no |
| J040 | J033 | docs,infra | success | no | yes |
| J041 | J012 | * | success | no | no |
| J042 | J023,J030 | * | success | no | no |
| J043 | J018 | * | failure | no | yes |
| J044 | - | * | success | no | no |
| J045 | J004 | docs,infra | success | no | yes |
| J046 | J011 | api,worker | success | no | no |
| J047 | - | docs | success | no | yes |
| J048 | J042 | docs,worker | failure | no | no |
| J049 | - | api,db | success | no | no |
| J050 | - | api,infra | success | no | no |
| J051 | J041 | * | success | no | no |
| J052 | J041 | api,db | failure | no | no |
| J053 | J016 | api | failure | no | no |
| J054 | J044 | db,infra | success | no | yes |
| J055 | J008 | db,frontend | success | no | no |
| J056 | - | worker | success | no | no |
| J057 | - | db,docs | success | no | no |
| J058 | J002,J032,J041 | frontend | success | no | no |
| J059 | - | worker | success | no | yes |
| J060 | J006,J033,J052 | db | success | no | no |
| J061 | J014 | * | success | yes | no |
| J062 | - | infra | failure | no | no |
| J063 | J039 | infra | success | yes | no |
| J064 | - | worker | success | no | no |
| J065 | - | worker | success | no | no |
| J066 | J048 | api | success | yes | no |
| J067 | J010 | docs,worker | success | yes | yes |
| J068 | J029,J050 | docs | success | no | no |
| J069 | J001 | * | success | yes | no |
| J070 | J057 | api,db | success | no | yes |
| J071 | - | db,worker | success | no | yes |
| J072 | J049,J059,J071 | * | success | yes | no |
| J073 | J001 | frontend | success | no | yes |
| J074 | J021,J050 | infra,worker | success | no | no |
| J075 | - | * | success | no | no |
| J076 | - | db | success | no | no |
| J077 | J054,J070 | docs | success | no | no |
| J078 | - | * | success | no | yes |
| J079 | J036,J052 | * | success | no | no |
| J080 | J033 | api,worker | success | no | no |
| J081 | - | frontend | success | no | yes |
| J082 | - | * | failure | no | no |
| J083 | J021,J030,J038 | db,worker | success | no | no |
| J084 | J005,J062 | db | success | no | no |
| J085 | J006 | db,infra | failure | no | no |
| J086 | J001,J041,J080 | * | failure | no | no |
| J087 | J024,J085 | * | failure | no | no |
| J088 | J076 | api,db | failure | no | no |
| J089 | J061 | frontend | failure | no | no |
| J090 | J015,J029 | * | success | no | no |
| J091 | - | docs,frontend | success | no | no |
| J092 | - | * | success | no | no |
| J093 | - | docs,worker | failure | no | yes |
| J094 | J039,J056 | infra | success | no | no |
| J095 | - | frontend | success | yes | no |
| J096 | - | infra | failure | no | no |
| J097 | J072 | api,db | success | no | yes |
| J098 | - | frontend,infra | success | no | no |
| J099 | - | api,infra | success | no | no |
| J100 | J010,J087 | infra,worker | success | yes | no |
-->
ran=J001,J002,J003,J007,J012,J014,J020,J025,J027,J032,J036,J041,J044,J049,J050,J051,J052,J054,J057,J061,J069,J070,J071,J075,J076,J078,J082,J088,J092,J099;blocked=J005,J008,J009,J013,J015,J019,J024,J026,J028,J029,J031,J034,J038,J039,J042,J043,J046,J053,J055,J060,J066,J072,J079,J080,J083,J084,J085,J086,J087,J090,J097;merge=no
