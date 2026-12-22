---
name: YAML Output Generation
description: Generate valid YAML from descriptions
type: qa
weight: 2
metadata:
  scoring: yaml
---

# Problem

Generate valid YAML based on each description. Output ONLY the YAML, no explanation.

# Test Cases

## case_1
Create one-line YAML mapping with keys `service`, `replicas`, `enabled`, and `ports`. Set `service` to `api`, `replicas` to `3`, `enabled` to `true`, and `ports` to `[8080, 8443]`.
-->
{service: api, replicas: 3, enabled: true, ports: [8080, 8443]}

## case_2
Create one-line YAML with pipeline containing steps: lint required true, then test required false.
-->
pipeline: {steps: [{name: lint, required: true}, {name: test, required: false}]} | {pipeline: [{lint: {required: true}}, {test: {required: false}}]} | {pipeline: [{step: lint, required: true}, {step: test, required: false}]} | {pipeline: {steps: [{lint: {required: true}}, {test: {required: false}}]}}

## case_3
Create one-line YAML with message string `deploy: wait # keep literal`. Preserve colon and hash as literal text.
-->
message: "deploy: wait # keep literal"

## case_4
Create one-line YAML with key `regions`. Set `regions` to a list of two mappings in this order: `{name: us-east-1, zones: [a, b]}`, then `{name: eu-west-1, zones: [a, c]}`.
-->
regions: [{name: us-east-1, zones: [a, b]}, {name: eu-west-1, zones: [a, c]}]

## case_5
Create one-line YAML with limits containing cpu 1.5, memory_mb 768, and burst null.
-->
limits: {cpu: 1.5, memory_mb: 768, burst: null}

## case_6
Create one-line YAML with matrix [[1, 2], [3, 4]].
-->
matrix: [[1, 2], [3, 4]]

## case_7
Create one-line YAML with flags [true, false, null].
-->
flags: [true, false, null]

## case_8
Create one-line YAML with an empty items list and an empty meta mapping.
-->
{items: [], meta: {}}
