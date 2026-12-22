# Decisions V1

Decisions V1 compares software-engineering decisions through TypeSafe's System One API and OpenAI's Decisions API. The active revision, `decisions-v1.3`, contains 211 fixed problems: our original 100 plus all 111 public hard cases from JevBench. Each provider receives the same evidence, instructions, options, and ordered score levels. Expected labels, grading rationales, and oracle outputs remain local.

| Category | Choice | Predicate/Noul | Score | Total |
|---|---:|---:|---:|---:|
| Controlled causal diagnosis | 20 | 0 | 0 | 20 |
| Engineering actions | 20 | 0 | 0 | 20 |
| Evidence entailment | 0 | 20 | 0 | 20 |
| Transaction concurrency | 0 | 10 | 0 | 10 |
| RCA judging | 0 | 0 | 20 | 20 |
| Release judging | 0 | 0 | 10 | 10 |
| JevBench public hard cases | 67 | 38 | 6 | 111 |
| Total | 107 | 68 | 36 | 211 |

The causal questions require one of eight hypotheses to match all 16 rows of a controlled failure matrix, including healthy controls. Engineering actions cover posterior expected customer harm, live schema migrations with multiple consumers, and SQL that must handle retries, NULL timeouts, traffic scope, and time-window boundaries. Evidence questions require clock-offset reasoning or exact logical-request counts. Concurrency questions require tracking committed and uncommitted reservations through transaction interleavings.

The RCA questions supply an immediate cause and eight deeper findings. A candidate mixes semantic paraphrases, duplicates, explicit denials, provisional hypotheses, symptoms, and unrelated observations. The score is the number of distinct deeper findings asserted as established. These questions follow the supplied-ground-truth approach used in SRE Arena's causal-chain judge. They measure finding-count agreement, not the full DeepJudge workflow. Release questions count six gates using weighted request rates, burn rates, latency histograms, queue depth, exact release-head checks, and telemetry coverage.

Numerical labels use exact rational arithmetic, exhaustive truth tables, SQLite queries compared with an independent row-policy oracle, or explicit state simulation. RCA labels use authored semantic alignment with recorded matched finding IDs. The [builder](../scripts/build_decisions_hard_v1.py) validates its labels before writing the corpus. No model supplies the original 100 ground-truth labels. These are authored software vignettes, not replayed production incidents. The JevBench additions retain its published, cross-reviewed ground truth. The [import manifest](../reports/decisions_v1_import/manifest.json) pins its source commit, source bytes, and schema adaptations. The [source notes](../reports/decisions_v1_import/README.md) describe its studies and MIT attribution. All 111 public hard cases are included, with no selection based on published model outcomes.

The frozen corpus is [cases.json](../problems/decisions_v1/cases.json). It contains all 211 problems directly. Problem loading and benchmark execution do not fetch JevBench data or require its repository, study files, or import tool. Its file checksum is checked before loading. Each case also has a content hash, source group, provenance, expected label, and rationale. Choice ordering is fixed before execution. Score levels retain their ordinal order. The corpus was frozen before either provider ran. If a later change is needed, create a new revision and preserve the old corpus and captures.

## Scoring

**Score gives equal weight to label accuracy and probability quality. Higher is better.** The formula is `100 × (0.5 × label accuracy + 0.5 × (1 − normalized Brier loss))`. Per-case credit is `0.5 × correct + 0.5 × (1 − Brier)`, where `correct` is 1 for the right label and 0 otherwise. The 50/50 weights were chosen on September 29, 2026, after reviewing the initial results. This changes the ranking formula and preserves the frozen corpus, ground truth, and saved model answers. Correct-label counts remain visible in the ranking table. Detailed probability metrics remain available in comparison reports.

Normalized Brier loss measures probability quality. Lower is better. For Choice and Score, the loss is `0.5 × sum((p[k] − y[k])²)`, where `y` is one-hot ground truth. For Predicate, the equivalent binary loss is `(p_yes − y)²`. All three have range [0,1]. A perfect distribution has loss 0. A certain wrong answer has loss 1. The factor of one-half gives the multiclass formula the same range as the binary formula. For ten JevBench forecasting cases, gold is a known distribution `t`, not a certain outcome. Their expected loss is `0.5 × sum(p[k]² − 2 × p[k] × t[k] + t[k])`. For Predicate, it is `p_yes² − 2 × p_yes × t_yes + t_yes`. The ideal forecast has irreducible loss `0.5 × (1 − sum(t[k]²))`, so even a perfect forecast need not score 100. For example, a binary target of 0.65 has ideal loss 0.2275, while a certain yes prediction has loss 0.35. Accuracy still compares against the modal label. Log loss becomes cross-entropy, and diagnostics retain Brier regret above the irreducible loss. Quadratic loss is a strictly proper scoring rule: expected loss is minimized by reporting the true probability distribution. This property describes the Brier component. See [Gneiting and Raftery, 2007](https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jasa.pdf).

For example, a correct Predicate answer with probability 0.51 has loss 0.2401. A probability of 0.99 has loss 0.0001. If the label is false, those predictions have losses 0.2601 and 0.9801. This penalizes confident mistakes while distinguishing uncertain correct answers from near-certain correct answers.

Fresh runs store the blended per-case credit. Historical captures retain their original probability-only credit, and the API and current reports derive the blended Score from their saved correctness and Brier metrics. This requires no model reruns or capture changes. Archived reports and runtime records retain their original scoring convention. Raw Brier loss remains available in the API and comparison report. Cost-adjusted score is hidden for this suite. Predicate label accuracy thresholds the yes probability at 0.5. Choice accuracy uses the selected option. Score accuracy uses the most probable level, not the rounded probability-weighted mean. Score questions also report normalized mean-score error and ranked probability score, which preserves ordinal distance between levels. Brier itself treats levels as distinct classes.

Uniform probabilities have loss 0.25 for a Predicate and `0.5 × (1 − 1/K)` for a K-class question. Brier values therefore depend on the number of classes and the corpus mix. Compare providers on the same frozen corpus and inspect results by primitive. Do not interpret `1 − Brier` as accuracy or rescale it to force a target result. The 60–70% development target applies to label accuracy.

Provider failures receive zero stored credit, count as incorrect for accuracy, and remain outside probability-loss averages. A run is complete only when all 211 cases have valid typed answers. Only complete matched runs support the final comparison. Log loss clips zero ground-truth probability at `1e-15`. Provider confidence is retained separately and is not assumed to have the same meaning across providers.

## Run and resume

```bash
# Run pinned Jev 1.13.0, then GPT-6 Luna.
uv run ./run_decisions.py --provider both --max-workers 4

# Repair only missing or unscored provider failures for one model.
uv run ./run_decisions.py --provider typesafe --continue
uv run ./run_decisions.py --provider openai --continue

# Regenerate the comparison without model calls or snapshot changes.
uv run ./run_decisions.py --report-only
```

TypeSafe credentials come from `TYPESAFE_API_KEY` or `--typesafe-key-file`. OpenAI credentials come from `OPENAI_API_KEY` or `--openai-key-file`. Credentials are sent in authentication headers and are not stored in snapshots or reports.

The adapters call native endpoints: Jev uses `https://api.typesafe.ai/v1/systemone`, and Luna uses `https://api.openai.com/v1/decisions`. Predicate questions become TypeSafe Noul questions. Choice options become TypeSafe criteria maps. Ordered score levels become TypeSafe criteria arrays. Both providers receive the same serialized state string, and each request asks one question. There is no text-generation fallback or LLM grader.

Observed native responses round probabilities and scores to two decimal places. The adapter accepts bounded rounding error and normalizes the returned distribution before calculating metrics. Raw responses and provider mean scores remain available. If an adapter fix makes a saved unscored response valid, continuation grades that response locally before attempting another model call.

One process holds the snapshot mutation lock throughout execution. Progress is exported after every ten answers. A fresh execution reserves one of the model's ten allowed fresh-run slots before the first request. `--continue` preserves scored wrong answers and does not consume another slot. A changed frozen corpus cannot be resumed. HTTP 429, 529, and 503 responses have bounded retries; malformed answers remain unscored provider failures.

Snapshots live under `~/.brumark/results/decisions_v1/models/` by default (or the directory passed to `--results-dir`). The dashboard exposes Decisions V1 through its suite selector or `?suite=decisions_v1`. Its rankings and comparisons are separate from V1. Speed uses valid decisions per second of summed request time, rather than output tokens per second. Luna reports one output token per decision, while Jev reports many output tokens; those counters are not comparable generation-throughput measures. Stored provider usage and cost accounting remain unchanged. The decision rate is a per-request measure, not aggregate throughput across parallel workers. Fixed decision grades cannot be manually overridden. Display names hide internal case IDs and use descriptive titles without changing frozen identities, hashes, or result URLs.

### Local Cloudflare Clef

`serve_clef.py` loads pinned Cloudflare weights and the native joint decision head. It uses an isolated `uv` script environment, without adding GPU dependencies to BruMark's backend. The default NF4 path quantizes backbone linear layers to four bits while keeping the joint head and output embeddings in BF16. Quantization is part of each local model ID: `cloudflare/clef-flash:nf4` or `cloudflare/clef-flash:bf16`. Cloudflare's documented BF16 serving recipe targets larger datacenter GPUs.

```bash
# Serve the pinned 9B Flash release on the local CUDA GPU.
HF_ENABLE_PARALLEL_LOADING=false UV_CACHE_DIR="$HOME/.cache/brumark-clef-uv" \
  uv run --script serve_clef.py \
  --model clef-flash --quantization nf4 \
  --revision 8b2e5fd17c09fd49bc2880b805d5323ec7ff4ff3

# Check identity before benchmarking the frozen 211 cases.
curl -fsS http://127.0.0.1:8768/health
uv run ./run_decisions.py --provider clef --clef-model clef-flash \
  --clef-quantization nf4 \
  --clef-revision 8b2e5fd17c09fd49bc2880b805d5323ec7ff4ff3 \
  --max-workers 1 --report-dir reports/decisions_v1_clef
```

Use a memory limit when loading on a shared workstation. The server rejects input over its context limit instead of truncating state. Each saved answer records the immutable revision and quantization; the adapter checks both before scoring. Local inference costs are unmeasured. Add `--continue` to repair missing or provider-failed answers while preserving scored incorrect answers. Reports go to a separate directory and the dashboard loads the new model from the canonical snapshot store.

### Hosted Cloudflare Workers AI Clef

The [hosted comparison](../reports/decisions_v1_cloudflare/decisions_v1_comparison.md) contains complete 211-case runs for both models. Clef scored 72.03 with 140 correct labels (66.4%); Clef Flash scored 63.84 with 118 correct labels (55.9%). Both runs returned valid answers for every case without provider errors. The local Flash NF4 capture remains a separate comparison.

Use `--provider cloudflare` to call Workers AI directly. `--clef-model` selects `clef` or `clef-flash`; hosted result IDs are `cloudflare/clef` and `cloudflare/clef-flash`. They remain separate from the quantized local IDs. The adapter sends the native typed question to the account's `/ai/run/@cf/cloudflare/{model}` endpoint and verifies that the returned model alias matches the request. Cloudflare does not expose an immutable hosted weights revision, so the saved run records the alias and a SHA-256 fingerprint of the account ID. Continuation requires the same model and account. The account ID and API token are not saved in run metadata.

Credentials come from `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, or from a plain `KEY=value` file passed with `--cloudflare-env-file`. The parser reads only those keys and never executes the file. Do not put credentials in command-line arguments. Cloudflare's daily free-quota error code 3036 stops immediately. Other HTTP 429, 503, and 529 responses have at most three attempts, including the documented temporary capacity error. The runner does not upgrade a plan or top up usage.

```bash
# Run one model at a time with bounded request concurrency.
uv run ./run_decisions.py --provider cloudflare --clef-model clef \
  --max-workers 1 --report-dir reports/decisions_v1_cloudflare
uv run ./run_decisions.py --provider cloudflare --clef-model clef-flash \
  --max-workers 1 --report-dir reports/decisions_v1_cloudflare

# Use a protected plain KEY=value file instead of exported environment values.
uv run ./run_decisions.py --provider cloudflare --clef-model clef-flash \
  --cloudflare-env-file ~/.config/cloudflare/workers-ai.env --max-workers 1 \
  --report-dir reports/decisions_v1_cloudflare
```

As of October 13, 2026, [Clef](https://developers.cloudflare.com/workers-ai/models/clef/) lists an input-only rate of $0.24 per million tokens, and [Clef Flash](https://developers.cloudflare.com/workers-ai/models/clef-flash/) lists $0.038 per million; neither page lists an output-token charge. The adapter estimates cost from reported input tokens. Account free allowances and quotas can vary, so an estimate of zero does not guarantee a free run. The [Workers AI error reference](https://developers.cloudflare.com/workers-ai/platform/errors/) documents code 3036 for daily free-quota exhaustion and 3040 for temporary capacity limits. The frozen 211-case payload audit measured a largest serialized request of 16,335 UTF-8 bytes, below Clef Flash's documented 24,576-token context under a conservative byte-for-token bound. This is a payload-size bound, not a tokenizer measurement. Requests over 23,552 serialized bytes are rejected locally to leave margin for request framing. Reports use `reports/decisions_v1_cloudflare` by default for hosted runs.

## Results and limits

### Local models

The [local comparison](../reports/decisions_v1_local_comparison.md) uses the same frozen corpus for Laya 421M, Kev 0.8B/4B/9B, and SemIf 0.8B/2B/4B/9B. The [model manifest](../src/decisions/local_models.json) pins upstream revisions, Q8 pack byte counts, SHA-256 checksums, and the Kevala inference engine. Seven packs have pinned download URLs. SemIf 9B has a local build recipe that uses the pinned Qwen3.5-9B checkpoint. Its separate converter commit writes tensors directly to disk to reduce memory use. The inference engine remains frozen for comparison with earlier runs. The downloader verifies all pack bytes before serving. Weights stay outside the repository in `~/.cache/brumark/decisions/models/`.

Laya uses its trained encoder decision head. Kev uses its trained pointer head over Qwen3.5 Base at each declared size. SemIf uses the frozen Qwen3.5 instruction model at each declared size with the `direct-options-v1` prompt and logits restricted to the declared option labels. SemIf is a readout method, not a separate fine-tuned checkpoint. These runs use 8-bit weight packs. They do not establish full-precision checkpoint scores.

The Python HTTP bridge reuses Kevala's verified browser engine. It does not copy the transformer implementation into Python. Use a clean checkout at the manifest's `engine_commit` for inference and at its `converter_commit` for building packs. The example below uses separate worktrees. The server records runtime file hashes, model configuration, GPU backend, quantization, and state-cache policy. It keeps one model resident at a time and loads another model when requested.

```bash
# Verify or download seven packs and build SemIf 9B if needed.
# The build requires Rust and a clean Kevala checkout at converter_commit.
uv run ./download_decision_models.py

# Build SemIf 9B separately with an explicit converter checkout.
uv run ./build_decision_models.py --model semif-qwen3.5-9b --converter-dir ~/githubworkspace/kevala

# If the inference worktree does not exist, create it at the frozen engine commit.
git -C ~/githubworkspace/kevala worktree add --detach ~/.cache/brumark/decisions/kevala-runtime-967d2f4 967d2f4bcf0effb21a76181552a3998fff49bbf7
PATH="$HOME/.cargo/bin:$PATH" CARGO_BUILD_JOBS=2 bash ~/.cache/brumark/decisions/kevala-runtime-967d2f4/scripts/build-wasm.sh

# Start the localhost Python API with the frozen inference worktree.
uv run ./serve_local_decisions.py --engine-dir ~/.cache/brumark/decisions/kevala-runtime-967d2f4 --port 8766

# Open http://127.0.0.1:8766/ in the shared agent Chrome and keep its worker page open.
# Use another terminal to measure native input limits before inference.
node --expose-gc scripts/audit_decision_context.mjs ~/.cache/brumark/decisions/kevala-runtime-967d2f4

# Run one model at a time. Use --model all only for a deliberate fresh run of all eight.
uv run ./run_local_decisions.py --model laya
uv run ./run_local_decisions.py --model kev-0.8b
uv run ./run_local_decisions.py --model semif-qwen3.5-0.8b
uv run ./run_local_decisions.py --model kev-4b
uv run ./run_local_decisions.py --model semif-qwen3.5-4b
uv run ./run_local_decisions.py --model semif-qwen3.5-2b
uv run ./run_local_decisions.py --model kev-9b
uv run ./run_local_decisions.py --model semif-qwen3.5-9b

# Preserve scored wrong answers and repair only missing or unscored failures.
uv run ./run_local_decisions.py --model kev-0.8b --continue

# Rebuild distribution diagnostics without inference or snapshot changes.
uv run ./run_local_decisions.py --report-only
```

The local API accepts TypeSafe-style typed questions. It preserves insertion order because option order affects native readouts. A Python caller can use `requests.post("http://127.0.0.1:8766/v1/decisions", json={"model": "kev-0.8b", "state": "The deployment increased 5xx errors.", "questions": {"regression": {"type": "noul", "instructions": "Did error rates increase after deployment?"}}}, timeout=620)`. The response includes native answers, usage, runtime metadata, and inference time. Kev and SemIf also expose `raw_probabilities`, ordered by the supplied options. Predicate entries are `[P(false), P(true)]`. Score entries follow level order. Use those full-precision probabilities rather than the rounded native answer fields. Laya preserves its native four-decimal probabilities. Its separate act probability is not the probability of a predicate being true.

The [context audit](../reports/decisions_v1_local_context.json) calls Kevala's native tokenizer and preparation exports without inference. Laya's native limits are 512 total tokens and 192 question-head tokens. It truncates state text in 119 cases, instructions in 53 cases, and option text in 45 cases. These sets overlap, so 127 cases have some truncation. Kev and SemIf preserve all input text in all 211 cases at every tested size. Their largest requests use 3,897 and 4,033 tokens respectively. The report verifies actual inference token counts against the audit and shows Laya's 84 cases with complete input separately. This subset has a different task mix, so it does not isolate the effect of context length.

Local timing measures resident-model inference. It excludes download, model loading, and HTTP transport. API timings include network transport. Hardware and energy costs are not measured, so a zero API charge does not imply free inference. The distribution report includes the uniform-probability baseline, normalized entropy, probability assigned to the true label, wrong-answer certainty, fixed-bin reliability, and option-position counts. These are diagnostics on the frozen development corpus. No thresholds or temperatures are fitted to it.

On a 64 GiB Apple M4 Max, SemIf 2B and Kev 9B each completed all 211 problems with one model resident at a time. Their packs contain 2.13 GB and 8.96 GB respectively. All 17 reference answers matched their expected modes. Maximum probability differences from the pinned float32 references were 0.0288 for SemIf 2B and 0.0047 for Kev 9B. Swap use stayed at zero in the recorded ten-second samples. The macOS memory indicator reached a minimum of 50%. These measurements include other applications and do not establish an exact peak model allocation. The [runtime report](../reports/decisions_v1_local_runtime.json) records the checksums, reference checks, longest-input probes, and memory samples. The worker released the resident model after both runs.

SemIf 9B completed all 211 problems on the same laptop. Its blended Score is 60.81, with 112 correct labels (53.1%) and a median inference time of 3.44 seconds. SemIf 4B scored 57.70 with 99 correct labels. Their probability components are 68.53 and 68.49 respectively. The 9B model chose more correct labels but assigned higher probabilities to wrong answers, so its Brier improvement was small. The paired source-group intervals include zero for the accuracy and Brier differences. The runtime record retains the probability-only Score used at execution.

The SemIf 9B pack contains 8.96 GB. A second build reproduced its exact SHA-256 checksum. All ten BF16 reference checks matched the expected modes, with a maximum probability difference of 0.0476. Native prompt token IDs matched each reference exactly. The longest benchmark request used 4,033 tokens without truncation. The first conversion stopped after swap grew to 245.5 MB. The streamed converter, reference checks, and full benchmark added no observed swap growth. The macOS memory indicator reached a minimum of 48% during the benchmark. The [SemIf 9B runtime report](../reports/decisions_v1_semif9_runtime.json) records the reference limits and memory samples. The worker released the model after the run.

Closing the worker page stops browser inference. Stop the Python server to release its queue. The dashboard on port 5000 is a separate process.

### API comparison

The generated [comparison](../reports/decisions_v1_comparison.md) shows Brier loss, label accuracy, matched coverage, latency, cost estimates, and results by primitive and category. Its JSON companion retains machine-readable summaries. Snapshots retain each native response, probabilities, token usage, local grade, and provenance. Paired accuracy and Brier differences include a fixed-seed bootstrap over 31 source groups (21 original groups and ten JevBench family clusters) because variants share experiment designs or RCA families.

Jev costs use its [published input-only rate](https://docs.typesafe.ai/models.md) of $0.042 per million tokens. Luna costs use [GPT-6 Luna text rates](https://developers.openai.com/api/docs/models/gpt-6-luna) as an explicit estimate; Decisions endpoint rates are unverified. Reports cover persisted attempts, not separate smoke requests or provider bills.

The [initial probe](../reports/decisions_v1_initial_probe/README.md) preserves revision `decisions-v1.0`. The [easy baseline](../reports/decisions_v1_easy_baseline/README.md) preserves revision `decisions-v1.1`, where Jev reached 100% accuracy and Luna reached 98%. Those results exposed a ceiling effect. Revision `decisions-v1.2` replaced those cases with harder tasks. The [100-case baseline](../reports/decisions_v1_100_baseline/README.md) preserves that corpus and all five completed runs before the expansion. Revision `decisions-v1.3` retains those 100 cases and appends the 111 JevBench cases. It does not change old labels or rewrite archived captures.

This is a small development benchmark, not a hidden holdout or a representative sample of production incidents. Its difficulty was designed after observing the easy baseline. No BruMark answer from the harder revision was used to select its labels or change its corpus. The imported public cases have published results and may be familiar to trained models. Scores on the expanded corpus are reported separately for the original and imported cases. The 60–70% accuracy target is a calibration goal, not a guarantee. Preserve errors and inspect category-level results before choosing a model for a workflow.
