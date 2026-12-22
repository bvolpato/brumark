---
name: Staff Hard Build Cache Provenance
description: Trace transitive build inputs and detect stale cache hits
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_hard_problems.py
---

# Problem

Every graph edge `X <- A,B` means X's bytes depend on A and B transitively.
The artifact cache key contains only the listed source versions. A stale hit is
possible when a changed source affects the artifact but its version is absent
from the key. Ignore changed sources outside the artifact's transitive closure.

Output `stale=<yes|no>;missing=<alphabetical comma list or ->`.

# Test Cases

## case_1
Build graph:
- N1 <- S1,S2,S4,S5
- N2 <- N1,S2,S5
- N3 <- N2,S6
- N4 <- N1,S5,S7,S8
- N5 <- N2,S3
- N6 <- N3,S1,S3,S4
- artifact: N6
- changed sources: S2,S7
- cache key source versions: S1,S2,S3,S4,S5,S6,S7
-->
stale=no;missing=-
## case_2
Build graph:
- N1 <- S3,S5,S7
- N2 <- S3,S8
- N3 <- N2,S1,S2,S7
- N4 <- N1,S4,S7
- N5 <- N3,S7,S8
- N6 <- N2,N3,S4,S7
- artifact: N6
- changed sources: S2,S8
- cache key source versions: S1,S4,S5,S6,S7
-->
stale=yes;missing=S2,S8
## case_3
Build graph:
- N1 <- S2,S3,S6
- N2 <- S2,S3,S4,S8
- N3 <- S1,S2,S3
- N4 <- S2,S7
- N5 <- S6,S7
- N6 <- N4,N5,S1,S4
- artifact: N6
- changed sources: S2,S4
- cache key source versions: S2,S3,S4,S5,S8
-->
stale=no;missing=-
## case_4
Build graph:
- N1 <- S2,S3,S6,S8
- N2 <- S3,S6,S7
- N3 <- N1,S2,S7,S8
- N4 <- N1,N2
- N5 <- N1,S3,S5
- N6 <- N3,N4,N5,S2
- artifact: N6
- changed sources: S3,S8
- cache key source versions: S3,S6
-->
stale=yes;missing=S8
## case_5
Build graph:
- N1 <- S4,S5
- N2 <- S2,S5
- N3 <- N2,S2,S6,S7
- N4 <- S1,S2
- N5 <- N4,S2,S3
- N6 <- S6,S8
- artifact: N6
- changed sources: S1,S7,S8
- cache key source versions: S5,S6,S8
-->
stale=no;missing=-
## case_6
Build graph:
- N1 <- S5,S6,S8
- N2 <- S1,S3,S8
- N3 <- N1,S3
- N4 <- S1,S2,S6
- N5 <- S1,S4
- N6 <- S1,S2,S4,S8
- artifact: N6
- changed sources: S1,S3
- cache key source versions: S3,S4,S5,S6,S7,S8
-->
stale=yes;missing=S1
## case_7
Build graph:
- N1 <- S1,S2,S3,S5
- N2 <- S1,S4
- N3 <- N2,S8
- N4 <- N1,S8
- N5 <- N3,S2,S7
- N6 <- N1,N2,S6,S7
- artifact: N6
- changed sources: S1,S2,S4,S5
- cache key source versions: S1,S2,S3,S4,S5,S6,S7,S8
-->
stale=no;missing=-
## case_8
Build graph:
- N1 <- S1,S7,S8
- N2 <- N1,S2,S7
- N3 <- S1,S3
- N4 <- N1,S4,S6,S7
- N5 <- N3,S3
- N6 <- N1,N4,S6
- artifact: N6
- changed sources: S1,S2,S3,S6
- cache key source versions: S2,S3,S5,S6,S7,S8
-->
stale=yes;missing=S1
## case_9
Build graph:
- N1 <- S2,S6,S8
- N2 <- S2,S8
- N3 <- S1,S3,S4,S7
- N4 <- N1,S4,S5
- N5 <- N1,N3
- N6 <- N1,N2,S4
- artifact: N6
- changed sources: S1,S2
- cache key source versions: S1,S2,S3,S4,S6,S8
-->
stale=no;missing=-
## case_10
Build graph:
- N1 <- S1,S3,S4,S6
- N2 <- S4,S7,S8
- N3 <- S3,S6
- N4 <- N3,S1,S3
- N5 <- N3,N4,S3
- N6 <- N1,N3,S1,S7
- artifact: N6
- changed sources: S5,S8
- cache key source versions: S1,S2,S3,S7
-->
stale=no;missing=-
## case_11
Build graph:
- N1 <- S1,S2,S3,S4
- N2 <- S1,S4,S6
- N3 <- N2,S8
- N4 <- N2,S2,S4
- N5 <- S1,S4,S7,S8
- N6 <- N4,S1,S5,S8
- artifact: N6
- changed sources: S6,S8
- cache key source versions: S3,S4,S5,S6,S8
-->
stale=no;missing=-
## case_12
Build graph:
- N1 <- S2,S5,S6
- N2 <- N1,S4,S5
- N3 <- N1,S4
- N4 <- S4,S6,S7
- N5 <- N4,S1
- N6 <- N4,S8
- artifact: N6
- changed sources: S1,S6,S8
- cache key source versions: S2,S3,S7,S8
-->
stale=yes;missing=S6
