---
name: Datadog Analysis - Monitor Window Evaluation
description: Evaluate threshold windows from telemetry samples.
type: qa
weight: 4.0
metadata:
  generated_by: scripts/generate_datadog_skill_problems.py
---

# Problem

Answer each Datadog operational-analysis question. Return only requested value.

# Test Cases

## case_1
A monitor alerts when at least 3 consecutive one-minute samples exceed 80. Samples: 72, 85, 91, 88, 79. Does it alert?
-->
Yes

## case_2
A monitor alerts when at least 4 of last 5 samples are at least 10. Samples: 10, 9, 12, 11, 10. Does it alert?
-->
Yes

## case_3
A monitor alerts when average of samples exceeds 50. Samples: 40, 55, 65, 35. Does it alert?
-->
No

## case_4
A recovery requires 3 consecutive samples below 20. Samples: 24, 18, 17, 19. Does it recover?
-->
Yes
