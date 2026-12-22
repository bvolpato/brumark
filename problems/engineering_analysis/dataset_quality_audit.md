---
name: Dataset Quality Audit
description: Diagnose leakage, duplication, imbalance, and semantic validation gaps in synthetic datasets
type: qa
weight: 8
metadata:
  synthetic: true
  use_judge: true
  judge_weight: 1.0
---

# Problem

Identify the primary dataset-quality issue or remediation. Output only the shortest precise answer.

# Test Cases

## case_1
The test split contains 500 rows. One hundred are exact copies introduced by upsampling after the split. What should happen before evaluation?
-->
remove duplicate test rows
deduplicate the test split
deduplicate the test set
Deduplicate
Deduplicate test rows
Remove duplicates from test
remove duplicates from test
Remove duplicates from test.
Remove duplicates from test set
Remove the duplicated test rows
Remove duplicates from the test split
remove the 100 copies from the test set
Deduplicate test set - remove duplicated rows
remove the 100 duplicates from the test split
remove the 100 leaked copies from the test split
Remove duplicates from test set before evaluation
Remove the duplicate rows from the test split (deduplicate test set)
Remove duplicates from the test split (deduplicate before evaluation)
Remove the 100 duplicates from the test split (deduplicate before evaluation)
Remove the duplicated rows from the test split (deduplicate before evaluation)
Remove the 100 duplicate rows from the test set (deduplicate) before evaluation
Remove the 100 duplicated rows from the test split (deduplicate before evaluation)

## case_2
Training and test examples use different text, but 28 test examples refer to incident IDs also present in training. What issue is this?
-->
train-test leakage
train test leakage
incident-ID leakage
entity leakage
incident-level leakage
group leakage
Data leakage
entity/ID leakage
identifier leakage
Incident ID leakage
leakage via shared incident IDs
Data leakage / train-test ID leakage
Entity/ID leakage (train–test overlap)

## case_3
Every generated query parses and executes, but 22% of tasks reference metrics absent from the supplied synthetic environment. What validation is missing?
-->
semantic validation
semantic validation gap
metric-availability validation
environment-grounding validation
schema/metric coverage check
schema/environment validation
Metric existence validation
Metric-existence validation
environment/metric validation
Metric availability validation
environment/schema completeness check
environment/metric coverage validation
Environment/metric existence validation
Metric-existence validation against the environment.

## case_4
A binary dataset is 95% negative and 5% positive. A model reaches 95% accuracy by predicting negative for every row. What baseline exposes the problem?
-->
majority-class baseline
majority class baseline
Majority baseline
majority-class (always-negative) baseline
majority-class / always-negative baseline
Majority-class (always-negative) baseline.

## case_5
A forecasting dataset is split randomly, so training includes records from dates after records in test. What issue is this?
-->
future leakage
temporal leakage
use a time-based split to prevent future data leakage

## case_6
Rows differ only in case, repeated whitespace, and trailing punctuation, so exact-string deduplication misses them. What should happen first?
-->
normalize before deduplication
canonicalize before deduplication
normalize text before deduplication
normalize text
canonicalize text
Normalize
Normalization
Text normalization
normalize then deduplicate
Text normalization before deduplication
Text normalization / canonicalization before dedup
Text normalization before deduplication (fuzzy/normalized dedup)
Text normalization (lowercase, collapse whitespace, strip punctuation) before deduplication

## case_7
Eighteen percent of examples are truncated before the expected answer, and these rows are counted as model failures. What dataset artifact biases results?
-->
truncation bias
truncation artifact
truncated examples
Truncation
Input truncation
Answer truncation.
Truncation artifacts.
truncated gold answers
Truncated-example bias
Truncated input examples
truncated/incomplete gold answers

## case_8
A classifier's production labels are 40% positive, while its training labels were 5% positive. What issue should be investigated?
-->
distribution shift
label distribution shift
label distribution drift
label shift
Class-prior shift
Class-prior shift.
Label-prior shift.
label-distribution / prior shift
Label/prior shift (distribution drift between training and production)
