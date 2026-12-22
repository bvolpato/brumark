---
name: Staff XL Deterministic Build Scheduler
description: Simulate large dependency-aware builds on two deterministic workers
type: qa
weight: 30
metadata:
  synthetic: true
  generated_by: scripts/generate_staff_xl_problems.py
---

# Problem

Simulate each build:

- Exactly two non-preemptive workers.
- A task is ready when all dependencies complete.
- Fill free workers by higher priority, then task name alphabetically.
- Simultaneous completions are recorded alphabetically before new tasks start.

Output `time=<minutes>;order=<comma-separated completion order>`.

# Test Cases

## case_1
| Task | Duration | Priority | Dependencies |
|---|---:|---:|---|
| A | 3 | 6 | - |
| B | 8 | 1 | A |
| C | 5 | 7 | A,B |
| D | 5 | 3 | B |
| E | 12 | 6 | A,C |
| F | 8 | 1 | D |
| G | 10 | 1 | C |
| H | 4 | 4 | B,C,E,G |
| I | 10 | 4 | G |
| J | 7 | 2 | F,H |
| K | 8 | 4 | A,D,I,J |
| L | 11 | 6 | F,H |
| M | 3 | 8 | E |
| N | 4 | 2 | C,F |
| O | 11 | 7 | - |
| P | 5 | 1 | C,D,L |
| Q | 12 | 5 | - |
| R | 8 | 1 | O |
| S | 3 | 2 | - |
| T | 7 | 9 | B,E,L |
| U | 9 | 4 | L |
| V | 8 | 7 | A,R |
| W | 3 | 2 | G,R,V |
| X | 9 | 2 | - |
| Y | 7 | 6 | U |
| Z | 4 | 1 | J,K |
| AA | 6 | 4 | H,I,U |
| AB | 12 | 7 | G,H |
| AC | 5 | 1 | G |
| AD | 5 | 6 | Q |
| AE | 2 | 8 | AB,I,U |
| AF | 4 | 9 | K,T |
| AG | 2 | 3 | AF,U |
| AH | 8 | 9 | - |
| AI | 8 | 2 | AF,G,H,T |
-->
time=119;order=AH,A,O,S,Q,X,AD,B,C,R,V,E,D,M,F,G,N,H,I,AB,L,J,T,K,AF,U,AE,AI,Y,AG,AA,W,AC,P,Z
## case_2
| Task | Duration | Priority | Dependencies |
|---|---:|---:|---|
| A | 5 | 5 | - |
| B | 2 | 3 | A |
| C | 1 | 7 | A,B |
| D | 12 | 7 | B |
| E | 2 | 4 | A,B,C,D |
| F | 2 | 1 | C,D,E |
| G | 9 | 8 | - |
| H | 12 | 6 | B,E,F,G |
| I | 1 | 4 | B,F |
| J | 12 | 5 | - |
| K | 6 | 5 | D,E |
| L | 12 | 9 | F |
| M | 12 | 5 | B,F,K |
| N | 10 | 6 | D,L |
| O | 1 | 1 | C,F,H,J |
| P | 8 | 1 | F,J |
| Q | 10 | 1 | A,D,I,N |
| R | 10 | 7 | N |
| S | 5 | 1 | G |
| T | 1 | 9 | B,J,N,S |
| U | 3 | 4 | E,S |
| V | 1 | 5 | D,G,T |
| W | 12 | 6 | K,O,R |
| X | 7 | 7 | T |
| Y | 10 | 7 | Q |
| Z | 6 | 5 | R,U |
| AA | 8 | 1 | U,V |
| AB | 12 | 9 | W,Z |
| AC | 1 | 4 | I,U |
| AD | 5 | 5 | F,G,I,U |
| AE | 2 | 4 | A,G |
| AF | 2 | 8 | AB,V |
| AG | 1 | 3 | E |
| AH | 5 | 5 | AE,X |
| AI | 6 | 4 | G,S |
-->
time=111;order=A,G,AE,B,C,J,S,D,AI,E,U,AG,F,K,H,L,N,T,M,X,R,V,AH,I,Z,AC,AD,O,AA,W,P,AB,Q,AF,Y
## case_3
| Task | Duration | Priority | Dependencies |
|---|---:|---:|---|
| A | 9 | 1 | - |
| B | 8 | 9 | A |
| C | 7 | 7 | A,B |
| D | 11 | 8 | A,B,C |
| E | 7 | 6 | A,B,D |
| F | 2 | 8 | A,C,E |
| G | 1 | 4 | - |
| H | 8 | 9 | D,F,G |
| I | 12 | 9 | A,E |
| J | 12 | 4 | B,G |
| K | 10 | 4 | - |
| L | 7 | 3 | D,G,I |
| M | 10 | 5 | A |
| N | 9 | 6 | B,D |
| O | 2 | 6 | M |
| P | 4 | 5 | B,D,J,N |
| Q | 2 | 8 | B,L,P |
| R | 2 | 1 | I |
| S | 11 | 5 | I,Q |
| T | 12 | 1 | - |
| U | 6 | 9 | E,K,O,T |
| V | 2 | 2 | R |
| W | 9 | 4 | H,U |
| X | 5 | 6 | P,S |
| Y | 4 | 7 | M,N,P,Q |
| Z | 12 | 4 | L |
| AA | 4 | 3 | K,X |
| AB | 5 | 6 | H,K |
| AC | 7 | 1 | - |
| AD | 6 | 8 | Y |
| AE | 5 | 9 | D,I,P |
| AF | 2 | 7 | - |
| AG | 12 | 5 | Q |
| AH | 1 | 6 | I |
| AI | 8 | 6 | AF,AH |
-->
time=128;order=G,AF,A,K,B,M,O,C,J,D,AC,E,N,F,I,AH,H,AI,AB,P,L,AE,Q,Y,AD,Z,AG,S,R,V,X,AA,T,U,W
## case_4
| Task | Duration | Priority | Dependencies |
|---|---:|---:|---|
| A | 11 | 7 | - |
| B | 5 | 2 | A |
| C | 8 | 5 | A,B |
| D | 6 | 6 | - |
| E | 10 | 5 | C |
| F | 11 | 4 | B |
| G | 3 | 1 | B |
| H | 11 | 1 | - |
| I | 1 | 3 | D |
| J | 5 | 9 | C,E,H |
| K | 11 | 4 | - |
| L | 11 | 7 | - |
| M | 11 | 6 | E,H,L |
| N | 10 | 5 | D,F |
| O | 2 | 4 | - |
| P | 10 | 8 | G,H,K,O |
| Q | 7 | 3 | A |
| R | 9 | 4 | D,H,P,Q |
| S | 4 | 4 | G,N |
| T | 11 | 3 | G |
| U | 12 | 4 | F,K |
| V | 2 | 8 | D,I,K,S |
| W | 4 | 4 | G,H,S,T |
| X | 5 | 1 | H |
| Y | 10 | 2 | Q,S,X |
| Z | 6 | 5 | C,M,W |
| AA | 9 | 1 | L |
| AB | 9 | 7 | G,M,N |
| AC | 2 | 9 | G,S |
| AD | 11 | 7 | E,T |
| AE | 10 | 3 | Y |
| AF | 3 | 2 | H |
| AG | 3 | 6 | - |
| AH | 2 | 7 | W |
| AI | 2 | 4 | K,N,Z |
-->
time=132;order=A,L,AG,D,O,I,K,Q,B,AA,C,F,E,N,G,U,S,AC,V,T,H,AD,J,P,M,R,AB,W,AF,AH,X,Z,AI,Y,AE
## case_5
| Task | Duration | Priority | Dependencies |
|---|---:|---:|---|
| A | 8 | 5 | - |
| B | 3 | 5 | A |
| C | 9 | 9 | A,B |
| D | 5 | 3 | C |
| E | 4 | 8 | B,D |
| F | 9 | 3 | B,C,E |
| G | 5 | 8 | A,C,E,F |
| H | 7 | 5 | A |
| I | 9 | 8 | D,E,F |
| J | 8 | 9 | E,F,G |
| K | 7 | 2 | E |
| L | 9 | 4 | A,C,J,K |
| M | 7 | 9 | I |
| N | 3 | 1 | A,C,G,I |
| O | 10 | 8 | D,M |
| P | 1 | 4 | - |
| Q | 11 | 2 | C,N |
| R | 4 | 7 | A,L,P,Q |
| S | 8 | 6 | D |
| T | 8 | 1 | Q |
| U | 2 | 9 | - |
| V | 9 | 5 | E |
| W | 12 | 3 | C,U |
| X | 6 | 8 | K,R |
| Y | 8 | 6 | K,M |
| Z | 10 | 5 | L |
| AA | 12 | 1 | A,F,M |
| AB | 5 | 9 | M |
| AC | 8 | 4 | C,I,P,Y |
| AD | 3 | 6 | Z |
| AE | 6 | 5 | H,I |
| AF | 4 | 2 | O |
| AG | 12 | 3 | AD,I |
| AH | 10 | 6 | A,AD,Y |
| AI | 5 | 5 | AA |
-->
time=131;order=U,P,A,B,H,C,D,E,W,S,V,F,K,G,I,J,M,AE,AB,O,Y,L,AC,AF,Z,AD,AA,AI,AH,N,AG,Q,R,T,X
