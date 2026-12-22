# Decisions V1 problems

The complete 211-case benchmark is stored in [cases.json](../problems/decisions_v1/cases.json). BruMark loads that file directly and checks [cases.sha256](../problems/decisions_v1/cases.sha256). Problem loading needs no network access, external repository, dataset download, or import command.

All cases use BruMark's decision schema, categories, descriptive titles, typed ground truth, and grading. The original 100 cases remain unchanged. We copied 111 additional public hard cases from JevBench and adapted them once. Their source IDs and revision remain in provenance for credit and audit. The [MIT notice](../problems/decisions_v1/LICENSE.jevbench) preserves the required attribution.

Ten forecasting cases have a known ground-truth distribution. Expected probabilities stay local, and the evaluator uses expected Brier loss to grade them. The [design and run guide](decisions-v1.md) explains scoring and model adapters. The [historical import record](../reports/decisions_v1_import/README.md) documents the one-time copy and source studies. Those records are not dependencies of the problem loader or benchmark runner.

Revision `decisions-v1.3` is frozen before its first model run. For later edits, create a new revision and preserve this corpus and its captures.
