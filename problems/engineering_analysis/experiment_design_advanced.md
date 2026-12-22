---
name: Staff Experiment and Evaluation Design
description: Identify leakage, variance, pairing, and attribution errors in engineering evaluations
type: qa
weight: 20
metadata:
  synthetic: true
  answer_format: multiple_choice
---

# Problem

For each scenario, choose the best answer. Output only the option letter.

# Test Cases

## case_1
Many examples belong to the same customer. Random row splitting puts one customer's near-duplicate examples in train and test. What split is required?

A. A larger random split
B. A group split by customer
C. Stratification by label only
D. Upsampling the test set
-->
B

## case_2
A forecasting model is trained on records from June and evaluated on randomly selected records from May and June. What is the primary flaw?

A. Future information can leak into training
B. The test set is too balanced
C. Labels need one-hot encoding
D. The sample is paired
-->
A

## case_3
Two models answer the exact same 500 prompts. Which comparison best uses the shared prompt difficulty?

A. Compare two independent means
B. Compare only aggregate pass rates
C. Analyze paired per-prompt score differences
D. Shuffle prompts independently for each model
-->
C

## case_4
Twenty independent metrics are tested at `p < 0.05`, and the smallest p-value is reported. What is missing?

A. Min-max normalization
B. A larger training batch
C. Label smoothing
D. Multiple-comparison control or a preregistered primary metric
-->
D

## case_5
A run reports accuracy over successful API responses and omits all request failures from the denominator. What bias can result?

A. Recall bias
B. Selection bias
C. Quantization error
D. Observer drift
-->
B

## case_6
Model A wins within both easy and hard cohorts, but Model B wins after cohorts are aggregated because the models saw different cohort proportions. What is this?

A. Regression to the mean
B. Label leakage
C. Simpson's paradox
D. Survivorship censoring
-->
C

## case_7
Two models have overlapping marginal confidence intervals, but scores are paired by prompt. What is the correct significance target?

A. A confidence interval for the paired difference
B. Whether either marginal interval contains zero
C. The larger model's interval width
D. The union of both marginal intervals
-->
A

## case_8
Two otherwise identical runs use different evaluator versions. Which conclusion is justified?

A. The higher score proves the model improved
B. Temperature caused the delta
C. Corpus size is irrelevant
D. Model and evaluator effects are confounded
-->
D

## case_9
Paired scores for four prompts are:

| Prompt | Model A | Model B |
|---|---:|---:|
| 1 | 1 | 1 |
| 2 | 0 | 1 |
| 3 | 1 | 0 |
| 4 | 1 | 1 |

What is mean paired difference `A - B`?

A. -0.25
B. 0
C. 0.25
D. 0.5
-->
B

## case_10
Category scores are correctness 82 with weight 5, reliability 64 with weight 3, and efficiency 90 with weight 2. What is the weighted score?

A. 76.4
B. 77.2
C. 78.2
D. 79.4
-->
C

## case_11
A run has 180 passes, 20 scored failures, and 50 request failures. What is pass rate when request failures remain in the denominator?

A. 72%
B. 78.3%
C. 80%
D. 90%
-->
A

## case_12
Within easy prompts, A scores 90/100 and B scores 80/100. Within hard prompts, A scores 30/100 and B scores 20/100. A is evaluated on 20 easy and 80 hard prompts; B on 80 easy and 20 hard prompts. Which aggregate score is higher?

A. A at 42%
B. A at 66%
C. B at 68%
D. B at 72%
-->
C

## case_13
A 1,000-row test set contains groups of five exact duplicates. Treating each group as one independent observation, what is effective sample size?

A. 100
B. 200
C. 500
D. 1,000
-->
B

## case_14
Model A scores 78 using 2.4 million output tokens. Model B scores 72 using 1.2 million. Which has higher score points per million output tokens?

A. A, 32.5
B. A, 65
C. B, 32.5
D. B, 60
-->
D
