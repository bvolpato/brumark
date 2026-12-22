---
name: JSON Output Generation
description: Generate valid JSON from descriptions, testing structured output capability
type: qa
weight: 2
metadata:
  scoring: json
---

# Problem

Generate valid JSON based on each description. Output ONLY the JSON, no explanation.

# Test Cases

## case_1
Create a JSON object for service "api" with replicas 3, enabled true, and ports [8080, 8443].
-->
{"service": "api", "replicas": 3, "enabled": true, "ports": [8080, 8443]}

## case_2
Create a JSON array with two objects: id 1 with tags ["blue", "canary"], then id 2 with an empty tags array.
-->
[{"id": 1, "tags": ["blue", "canary"]}, {"id": 2, "tags": []}]

## case_3
Create a JSON object with message `She said "deploy".` and Windows path `C:\temp\app`. Escape characters correctly.
-->
{"message": "She said \"deploy\".", "path": "C:\\temp\\app"}

## case_4
Create a JSON object with matrix [[1, 2, 3], [4, 5, 6]] and transpose [[1, 4], [2, 5], [3, 6]].
-->
{"matrix": [[1, 2, 3], [4, 5, 6]], "transpose": [[1, 4], [2, 5], [3, 6]]}

## case_5
Create a JSON object with user containing name "Rao, Alice" and contact containing email null and verified false.
-->
{"user": {"name": "Rao, Alice", "contact": {"email": null, "verified": false}}} | {"user": {"name": "Rao, Alice"}, "contact": {"email": null, "verified": false}}

## case_6
Create a JSON object with events containing start at "2026-05-31T10:00:00Z" and stop at "2026-05-31T10:07:30Z", plus count 2. Each event is an object with type and at keys.
-->
{"events": [{"type": "start", "at": "2026-05-31T10:00:00Z"}, {"type": "stop", "at": "2026-05-31T10:07:30Z"}], "count": 2}

## case_7
Create a JSON object with an empty items array and an empty meta object.
-->
{"items": [], "meta": {}}

## case_8
Create a JSON object with thresholds containing warn 0.75 and critical 0.9, plus regions ["us-east-1", "eu-west-1"].
-->
{"thresholds": {"warn": 0.75, "critical": 0.9}, "regions": ["us-east-1", "eu-west-1"]}

## case_9
Create a JSON array containing, in order: null, true, false, 0, -3.5, and "x".
-->
[null, true, false, 0, -3.5, "x"]

## case_10
Create a JSON object with deployment containing strategy "rolling" and batches [2, 3, 5], and rollback containing automatic true and reasons ["error_rate", "latency"].
-->
{"deployment": {"strategy": "rolling", "batches": [2, 3, 5]}, "rollback": {"automatic": true, "reasons": ["error_rate", "latency"]}}
