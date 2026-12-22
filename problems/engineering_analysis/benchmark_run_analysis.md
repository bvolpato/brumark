---
name: Benchmark Run Analysis
description: Identify comparability, uncertainty, and efficiency issues in synthetic benchmark results
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Review each synthetic benchmark scenario. Output the shortest precise conclusion.

# Test Cases

## case_1
| Run | Model | Corpus | Judge | Temperature |
|---|---|---|---|---:|
| R1 | Cedar | v3 | J2 | 0 |
| R2 | Birch | v3 | J2 | 0 |
| R3 | Falcon | v2 | J2 | 0 |
| R4 | Maple | v3 | J1 | 0 |

Which pair is directly comparable on corpus and judge?
-->
R1 and R2
R1, R2

## case_2
A retry run reports 82%, but only 82 of 100 questions were graded. All 18 request failures are absent from the denominator. The original run reported 76% over all 100 questions. What bias can inflate the retry score?
-->
selection bias
survivorship bias from excluding failures
survivorship bias from excluding failed requests
survivorship bias
excluding failures from denominator

## case_3
Model A scores 71% with a 95% confidence interval of 68%-74%. Model B scores 73% with a 95% interval of 70%-76%. What is the defensible comparison?
-->
inconclusive
no significant difference
no statistically clear difference
no clear winner; 95% CIs overlap
no clear winner; CIs overlap
B is nominally higher; the difference is not statistically significant
tie / overlapping CIs
Overlapping CIs; no clear winner
No clear winner; intervals overlap
No statistically defensible difference
No statistically significant difference
overlap; not statistically distinguishable
overlapping CIs; not significantly different
No statistically significant difference, CIs overlap
No statistically significant difference; CIs overlap
CIs overlap; difference not statistically significant
No statistically significant difference (intervals overlap)
CIs overlap; difference is not statistically significant—B is not shown to be better than A
Intervals overlap; the difference is not statistically significant, so no defensible winner

## case_4
The same fixed 120-question sample produces scores of 66%, 71%, and 68% across three independent runs. What should be reported alongside the mean?
-->
evaluation variance
run-to-run variance
run-to-run standard deviation
run-to-run variability (e.g. SD or range)
run-to-run variability (e.g., standard deviation)
variance
standard deviation

## case_5
| Model | Score | Output tokens |
|---|---:|---:|
| A | 70% | 2,000,000 |
| B | 66% | 1,000,000 |

Using score points per million output tokens, which model is more efficient?
-->
model B
B

## case_6
Two runs use identical prompts and models, but one uses judge J1 and the other J2. What prevents attributing the score delta solely to the benchmarked model?
-->
judge confound
judge version confound
judge choice is a confounder
different judges confound the comparison
judge mismatch confounds the delta
confounded judge
Judge confounding
Judge change confounds the delta
Judge mismatch confounds comparison
Judge variation confounds the comparison
judge variation confounds the comparison
Judge variation confounds the score delta
Judge differences confound the comparison.
Judge difference confounds the delta; cannot attribute to model
Judge choice is a confound; the delta cannot be attributed solely to the model
The judge is a confound: J1 vs J2 grading differences could produce the delta, so it isn't attributable to the model.

## case_7
A candidate is 4 points ahead on corpus v9, while the baseline result is from corpus v8. What is the required comparison step?
-->
rerun on same corpus
rerun both on the same corpus
evaluate both on the same corpus version
compare both on the same corpus version
rerun the baseline on v9
re-run on same corpus
re-eval both on same corpus
Rerun baseline on corpus v9
Re-run baseline on corpus v9
Rerun the baseline on corpus v9.
Compare on the same corpus version
Must compare on same corpus version
re-eval both on same corpus version
Run both on the same corpus version
Rerun baseline on corpus v9 before comparing
Compare both models on the same corpus version
Re-run the baseline on corpus v9 for a same-corpus comparison
Rerun the baseline on corpus v9 (same corpus) before comparing
Re-run the baseline on corpus v9 (same corpus) before comparing
Re-run the baseline on corpus v9 (same corpus version) before comparing
Re-run the baseline on corpus v9 (same corpus/version) before comparing.
Re-run the baseline on corpus v9 (or the candidate on v8) so both share the same corpus
Re-run the baseline on corpus v9 (or the candidate on v8) so both use the same corpus before comparing.
Re-run the baseline on corpus v9 (or candidate on v8) so both are scored on the same corpus before comparing

## case_8
One 10-question category has weight 10 while every other category has weight 1. It determines most of the overall ranking. What should the analysis flag?
-->
weight sensitivity
ranking sensitivity to weights
disproportionate category weighting
ranking is dominated by an overweighted small category
an overweighted category dominates the ranking
weighting dominance
overweighting
overweighted category
overweighted tiny category
Overweighting of a small category
Disproportionate weighting dominates ranking
overweighted small category distorts ranking
overweighted tiny category / unstable ranking
Disproportionate weighting of a small category.
Flag disproportionate weighting dominating overall ranking
Weighting sensitivity: one over-weighted category dominates the ranking
